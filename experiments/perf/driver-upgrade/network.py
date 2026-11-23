"""Continuous HTTP/Redis traffic over real virtio NICs and component versions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import http.client
import json
import math
import os
import re
import shlex
import shutil
from pathlib import Path
import socket
import statistics
import subprocess
import sys
import threading
import time
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.perf.attribution.applications import SETUP, require_static_binary, measurement_files, observed_launch
from experiments.perf.attribution.run import record_inputs
from tools.kvm_guest import guest
from runtime.measure.host_contention import observe_host, contention_metrics


class Redis:
    def __init__(self, port):
        self.socket = socket.create_connection(('127.0.0.1', port), timeout=30)
        self.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.stream = self.socket.makefile('rb')

    def command(self, *args):
        values = [a if isinstance(a, bytes) else str(a).encode() for a in args]
        wire = b'*'+str(len(values)).encode()+b'\r\n'
        wire += b''.join(b'$'+str(len(v)).encode()+b'\r\n'+v+b'\r\n' for v in values)
        self.socket.sendall(wire)
        return self.reply()

    def reply(self):
        line = self.stream.readline()
        if not line: raise EOFError('Redis connection closed')
        kind, value = line[:1], line[1:-2]
        if kind == b'+': return value
        if kind == b'-': raise RuntimeError(value.decode(errors='replace'))
        if kind == b':': return int(value)
        if kind == b'$':
            length = int(value)
            if length == -1: return None
            body = self.stream.read(length)
            if len(body) != length or self.stream.read(2) != b'\r\n':
                raise EOFError('partial Redis bulk response')
            return body
        if kind == b'*': return [self.reply() for _ in range(int(value))]
        raise ValueError('unexpected Redis response')

    def close(self):
        self.stream.close(); self.socket.close()


def info(client, section):
    return dict(line.split(':', 1) for line in client.command('INFO', section).decode().splitlines()
                if line and not line.startswith('#') and ':' in line)


def free_port():
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


def worker(kind, side, port, index, barrier, window, stop, out):
    result = dict(kind=kind, side=side, worker=index, buckets={}, errors=[], expected={}, requests=0,
                  max_response_gap_ns=0)
    client = None
    try:
        if kind == 'http':
            client = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
            client.connect(); original_socket = client.sock
            client.request('GET', '/', headers={'Connection':'keep-alive'})
            response = client.getresponse(); body = response.read()
            identity = response.getheader('X-CS2-Connection')
            if response.status != 200 or body != b'x'*4096 or not identity or response.will_close:
                raise ValueError('HTTP warmup/keep-alive contract failed')
            result.update(server_connection=identity, local_endpoint=client.sock.getsockname())
        else:
            client = Redis(port)
            if client.command('PING') != b'PONG': raise ValueError('Redis warmup failed')
        barrier.wait(timeout=30)
        previous = time.perf_counter_ns()
        observations=[]
        while not stop.is_set() and (window.get('continuous') or time.monotonic() < window['end']):
            start = time.perf_counter_ns()
            if kind == 'http':
                client.request('GET', '/', headers={'Connection':'keep-alive'})
                response = client.getresponse(); body = response.read()
                if (response.status != 200 or body != b'x'*4096 or response.will_close or
                    response.getheader('X-CS2-Connection') != identity or client.sock is not original_socket):
                    raise ValueError('HTTP connection identity or payload changed')
            else:
                sequence = result['requests']
                key = f'cs2:writer:{index}:{sequence % 1000}'
                value = (f'{index}:{sequence}:'+('v'*256)).encode()
                if client.command('SET', key, value) != b'OK': raise ValueError('Redis SET failed')
                result['expected'][key] = value
            done = time.perf_counter_ns()
            if window.get('measured_window'):observations.append((start,done))
            bucket = int((time.monotonic()-window['start']))
            result['buckets'].setdefault(bucket, []).append(done-start)
            result['max_response_gap_ns'] = max(result['max_response_gap_ns'], done-previous)
            previous = done; result['requests'] += 1
        if window.get('measured_window'):
            result['total_requests']=result['requests'];result['buckets']={}
            result['switch_window_max_response_gap_ns']=result['max_response_gap_ns']
            begin=window.get('measured_start',float('inf'));end=window.get('measured_end',0)
            # Keep late completions of every request issued in the fixed
            # window, including a long response crossing its end.
            timed=[(start,done)for start,done in observations if begin<=start/1e9<end]
            result['requests']=len(timed)
            result['max_response_gap_ns']=max((right[1]-left[1]for left,right in zip(timed,timed[1:])),default=0)
            for start,done in timed:
                bucket=int(done/1e9-begin);result['buckets'].setdefault(bucket,[]).append(done-start)
            result['requests_after_rollback']=sum(done/1e9>=window.get('rollback_at',float('inf'))for start,done in observations)
            raw=out/f'latencies-{kind}-{side}-{index}.json.gz'
            raw.write_bytes(gzip.compress(json.dumps(observations).encode()))
            result['raw_latencies']=raw.name
        if kind == 'redis':
            result['replicas_acknowledging'] = client.command('WAIT', 1, 10000)
            if result['replicas_acknowledging'] != 1: raise ValueError('replica did not acknowledge writes')
    except Exception as error:
        result['errors'].append(dict(type=type(error).__name__, detail=str(error), host_monotonic=time.monotonic()))
        barrier.abort()
    finally:
        if client:
            try: client.close()
            except OSError: pass
        (out/f'worker-{kind}-{side}-{index}.json.gz').write_bytes(gzip.compress(json.dumps(result,default=lambda value:value.decode()).encode()))
    return result


def host_workload(out, ports, applications, seconds, processes, stop, phase_events=None, started_callback=None,
                  measured_window=False,expect_live=False,measurement_finished=None,post_seconds=5):
    replica_log = (out/'replica.log').open('wb')
    replica = subprocess.Popen([str(applications/'redis-server'),'--bind','127.0.0.1','--port',str(ports['replica']),
        '--save','','--appendonly','no','--replicaof','127.0.0.1',str(ports['redis']),
        '--dir',str(out)], stdout=replica_log, stderr=subprocess.STDOUT)
    processes.append((replica, replica_log))
    (out/'owned-processes.json').write_text(json.dumps({'replica_pid':replica.pid})+'\n')
    print('CS2 owned replica PID', replica.pid, flush=True)
    master = Redis(ports['redis']); slave = None
    try:
        deadline = time.monotonic()+30
        ready = False
        while not stop.is_set() and time.monotonic() < deadline:
            try:
                if replica.poll() is not None: raise RuntimeError('owned replica exited during startup')
                slave = Redis(ports['replica'])
                if int(info(slave, 'server').get('process_id',-1)) != replica.pid:
                    raise RuntimeError('replica port is not owned by this run')
                if info(slave, 'replication').get('master_link_status') == 'up':
                    ready = True; break
                slave.close(); slave = None
            except OSError:
                if slave: slave.close(); slave = None
            time.sleep(.1)
        if not ready: raise RuntimeError('replica startup/synchronization failed')
        before = info(master, 'stats'); replication_before = info(slave, 'replication')
        window = dict(measured_window=measured_window,continuous=measured_window)
        def start_window():
            start = time.monotonic(); window.update(start=start, end=start+seconds)
            if started_callback:
                started_callback()
        barrier = threading.Barrier(13, action=start_window)
        with ThreadPoolExecutor(max_workers=12) as pool:
            futures = [pool.submit(worker,'http',side,ports[side],i,barrier,window,stop,out)
                       for side in ('selected','peer') for i in range(4)]
            futures += [pool.submit(worker,'redis','selected',ports['redis'],i,barrier,window,stop,out) for i in range(4)]
            startup_error = None
            try: barrier.wait(timeout=30)
            except threading.BrokenBarrierError as error:
                startup_error = repr(error)
                window.setdefault('start', time.monotonic())
                window.setdefault('end', window['start'])
            if measured_window and startup_error is None:
                warm_started=window['start']
                while not stop.is_set():
                    live=next((e for e in phase_events or [] if e['phase']=='live'),None)
                    if live or (not expect_live and time.monotonic()>=warm_started+5):break
                    time.sleep(.01)
                if not stop.is_set():
                    begin=live['host_monotonic']if expect_live else time.monotonic()
                    window.update(start=begin,measured_start=begin,measured_end=begin+seconds)
                    while not stop.is_set() and time.monotonic()<begin+seconds:time.sleep(.01)
                    if measurement_finished:measurement_finished()
                    if expect_live:
                        while not stop.is_set():
                            rollback=next((e for e in phase_events or [] if e['phase']=='rollback'),None)
                            if rollback:window['rollback_at']=rollback['host_monotonic'];break
                            time.sleep(.01)
                    finish=time.monotonic()+post_seconds
                    while not stop.is_set() and time.monotonic()<finish:time.sleep(.01)
                window.update(continuous=False,end=time.monotonic())
            results = [f.result() for f in futures]
        after = info(master, 'stats'); replication_after = info(slave, 'replication')
        expected = {k:v for r in results for k,v in r['expected'].items()}
        mismatches = []
        keys = sorted(expected)
        for offset in range(0,len(keys),100):
            batch = keys[offset:offset+100]
            left = master.command('MGET',*batch); right = slave.command('MGET',*batch)
            if not all(isinstance(values,list) and len(values)==len(batch) for values in (left,right)):
                raise ValueError('MGET cardinality differs from requested keys')
            mismatches += [k for k,a,b in zip(batch,left,right) if a != expected[k] or b != expected[k]]
        sync_delta = {k:int(after.get(k,0))-int(before.get(k,0))
                      for k in ('sync_full','sync_partial_ok','sync_partial_err')}
        errors = [e for r in results for e in r['errors']]
        passed = (not errors and not mismatches and not any(sync_delta.values()) and
                  replication_after.get('master_link_status') == 'up' and
                  replication_before.get('master_replid') == replication_after.get('master_replid') and
                  all(r['requests'] for r in results))
        timeline = {}
        for r in results:
            for second,latencies in r['buckets'].items():
                timeline.setdefault((r['kind'],r['side'],second),[]).extend(latencies)
        with (out/'timeline.csv').open('w') as stream:
            writer = csv.writer(stream); writer.writerow(('application','device','second','phase','completed','p50_ms','p99_ms','max_ms'))
            for kind,side in [('http','selected'),('http','peer'),('redis','selected')]:
                last = max((key[2] for key in timeline if key[:2]==(kind,side)), default=-1)
                for second in range(max(math.ceil(seconds),last+1)):
                    values = sorted(timeline.get((kind,side,second),[]))
                    def phase_at(instant):
                        seen = [e for e in (phase_events or []) if e['host_monotonic'] <= instant]
                        return seen[-1]['phase'] if seen else 'before'
                    begin, end = (phase_at(window['start']+second+offset) for offset in (0,1))
                    phase = begin if begin == end else 'transition'
                    writer.writerow((kind,side,second,phase if second<seconds else 'drain',len(values),statistics.median(values)/1e6 if values else '',
                        values[max(0,math.ceil(.99*len(values))-1)]/1e6 if values else '',max(values)/1e6 if values else ''))
        for r in results: r.pop('buckets'); r.pop('expected')
        report = dict(baseline_only=True, upgrade_executed=False, passed=passed, seconds=seconds,
            ports=ports, connections=results, errors=errors, startup_error=startup_error,
            late_completions=sum(len(v) for key,v in timeline.items() if key[2]>=seconds), keys_checked=len(keys), mismatched_keys=mismatches,
            replication_sync_delta=sync_delta, replica_before=replication_before, replica_after=replication_after,
            http_continuity_failures=sum(bool(r['errors']) for r in results if r['kind']=='http'))
        if measured_window:report['measurement_window']=window
        (out/'host-results.json').write_text(json.dumps(report,indent=2)+'\n')
        return report
    finally:
        master.close()
        if slave: slave.close()


def launch():
    return SETUP+r'''
bb=/bin/busybox
for path in /sys/class/net/*; do
 nic=${path##*/}; mac=$($bb cat "$path/address")
 case "$mac" in
 52:54:00:71:00:01) $bb ifconfig "$nic" 10.71.0.15 netmask 255.255.255.0 up; echo "$nic" > /output/selected-interface ;;
 52:54:00:72:00:01) $bb ifconfig "$nic" 10.72.0.15 netmask 255.255.255.0 up; echo "$nic" > /output/peer-interface ;;
 esac
done
snapshot() {
 for file in /tmp/nginx/nginx.pid /tmp/nginx-selected/nginx.pid /tmp/nginx-peer/nginx.pid /tmp/redis/server.pid; do
  [ -r "$file" ] || continue
  pid=$($bb cat "$file")
  echo "$file $pid" >> /output/server-processes-$1
  $bb cat /proc/$pid/stat >> /output/server-processes-$1
  for child in $($bb cat /proc/$pid/task/$pid/children); do $bb cat /proc/$child/stat >> /output/server-processes-$1; done
 done
 for side in selected peer; do
  nic=$($bb cat /output/$side-interface)
  $bb readlink -f /sys/class/net/$nic/device > /output/$side-device-$1
  $bb readlink -f /sys/class/net/$nic/device/driver > /output/$side-driver-$1
  for counter in rx_packets tx_packets rx_dropped tx_dropped rx_errors tx_errors; do
   echo "$counter $($bb cat /sys/class/net/$nic/statistics/$counter)" >> /output/$side-counters-$1
  done
 done
}
mkdir -p /tmp/nginx/html /tmp/nginx/logs /tmp/redis
$bb dd if=/dev/zero bs=4096 count=1 2>/dev/null | $bb tr '\000' x > /tmp/nginx/html/index.html
cat > /tmp/nginx/nginx.conf <<'CONF'
user root;
worker_processes 4;
pid /tmp/nginx/nginx.pid;
error_log /tmp/nginx/logs/error.log warn;
events { worker_connections 1024; }
http { access_log off; keepalive_timeout 3600; keepalive_requests 100000000;
server { listen 8080; add_header X-CS2-Connection $connection always;
location / { root /tmp/nginx/html; } } }
CONF
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf
redis-server --bind 0.0.0.0 --protected-mode no --port 6379 --save '' --appendonly no --daemonize yes --pidfile /tmp/redis/server.pid --dir /tmp/redis --io-threads 4 --io-threads-do-reads yes
for attempt in $(seq 1 100); do
 if redis-cli ping > /output/redis-ready 2>/output/redis-ready.stderr; then break; fi
 sleep .05
done
grep -qx PONG /output/redis-ready
snapshot before
$bb stty -F /dev/ttyS0 -echo
echo CS2_NETWORK_READY > /dev/console
while :; do
 read command < /dev/ttyS0
 set -- $command
 case "$1" in
 CS2_WORKLOAD_START) $bb touch /output/host-load-active ;;
 CS2_NETWORK_FINISH) $bb touch /output/host-finished ;;
 CS2_MEASUREMENT_DONE) $bb touch /output/measurement-done ;;
 CS2_WITNESS_GO) $bb touch /output/witness-go-$2-$3 ;;
 CS2_WITNESS_RELEASE) $bb touch /output/witness-release-$2-$3 ;;
 esac
 [ ! -f /output/host-finished ] || [ ! -f /output/upgrade-done ] || break
done
snapshot after
redis-cli info replication > /output/master-final-replication
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit
redis-cli shutdown nosave
echo baseline-complete > /output/complete
'''


def publication_script(rounds, rules, hold, wait, scoped, peer, witness=False, witness_function='', diagnostic=False,
                       measured_window=False, captures=None,loader_diagnostic=False):
    """Existing entry/scoped links while the same HTTP/Redis connections run."""
    captures=captures or dict(before='',live='',rollback='')
    child=captures['live']+'/bin/busybox touch /output/live-$1-$2; while [ ! -f /output/release-$1 ]; do sleep .05; done'
    observation='''loader_pid=$!
   pids="$pids $loader_pid"
   $bb tail -n +1 -F /output/link-$round-$rule.log > /dev/console &
   tails="$tails $!"
   (
    previous=''
    while kill -0 "$loader_pid" 2>/dev/null; do
     current=''
     for process in /proc/[0-9]*; do
      [ "$($bb cat "$process/comm" 2>/dev/null)" = image-link ] || continue
      current="$current
$($bb cat "$process/stat" 2>/dev/null)"
     done
     if [ "$current" != "$previous" ]; then
      $bb printf 'CS2_LOADER_STAT%s\\n' "$current" > /dev/console
      previous=$current
     fi
     $bb sleep 5
    done
   ) &
   tails="$tails $!"''' if loader_diagnostic else 'pids="$pids $!"'
    return f'''
(
 while [ ! -f /output/host-load-active ] && [ ! -f /output/host-finished ]; do $bb sleep .05; done
 [ -f /output/host-load-active ] || {{ $bb touch /output/upgrade-done; echo CS2_UPGRADE_DONE > /dev/console; exit 0; }}
 for round in $($bb seq 1 {rounds}); do
  $bb sleep {wait}
  pids=''
  tails=''
  for rule in $($bb seq 1 {rules}); do
   plan=/switch/image.tsv
   scope=''
   if [ {int(scoped)} -eq 1 ]; then
    group=/sys/fs/cgroup/rule-$rule
    [ "$rule" -ne 1 ] || group=/sys/fs/cgroup/nginx-selected
    if [ {int(peer)} -eq 1 ] && [ "$rule" -eq 2 ]; then
     group=/sys/fs/cgroup/nginx-peer
     plan=/peer-switch/image.tsv
    fi
    $bb mkdir -p "$group"
    scope="--cgroup $group"
   fi
   {captures['before']}
   {'/usr/local/bin/strace -qq -ttt -T -e trace=bpf,close -o /output/switch-syscalls-$round-$rule.log' if measured_window else ''} /image-link --result /output/tx-$round-$rule.json --jit-metadata $scope "$plan" -- \
    $bb sh -c {shlex.quote(child)} sh "$round" "$rule" \
    > /output/link-$round-$rule.log 2>&1 &
   {observation}
  done
  while :; do
   live=0; alive=0
   for rule in $($bb seq 1 {rules}); do [ ! -f /output/live-$round-$rule ] || live=$((live+1)); done
   for pid in $pids; do kill -0 "$pid" 2>/dev/null && alive=$((alive+1)); done
   [ "$live" -ge {rules} ] && break
   [ "$alive" -ge {rules} ] || break
   $bb sleep .05
  done
  echo "$live" > /output/live-rules-$round
  snapshot live-$round
  echo "CS2_SWITCH live $round $live" > /dev/console
  {'while [ ! -f /output/measurement-done ]; do $bb sleep .01; done' if measured_window else ':'}
  if [ {int(diagnostic)} -eq 1 ]; then
   for rule in $($bb seq 1 {rules}); do $bb cat /output/link-$round-$rule.log > /dev/console; done
  fi
  if [ {int(witness)} -eq 1 ]; then
   for rule in $($bb seq 1 {rules}); do
    while IFS="$($bb printf '\\t')" read -r kind program id address length identity rc; do
     [ "$kind" = jit ] || continue
     [ "$rc" = 0 ] || continue
     [ "$identity" = btf_function ] || continue
     [ -z {shlex.quote(witness_function)} ] || [ "$program" = {shlex.quote(witness_function)} ] || continue
     $bb printf 'CS2_WITNESS_BEGIN %s %s %s %s %s %s %s\n' "$round" "$rule" "$id" "$address" "$length" "$identity" "$$" > /dev/console
     while [ ! -f /output/witness-go-$round-$rule ]; do $bb sleep .05; done
     $bb sleep 1
     echo "CS2_WITNESS_DONE $round $rule" > /dev/console
     while [ ! -f /output/witness-release-$round-$rule ]; do $bb sleep .05; done
     break
    done < /output/link-$round-$rule.log
   done
  fi
  $bb sleep {hold}
  $bb touch /output/release-$round
  for pid in $pids; do
   if wait "$pid"; then echo 0; else echo $?; fi >> /output/rule-rc-$round
  done
  for tail_pid in $tails; do kill "$tail_pid" 2>/dev/null || :; wait "$tail_pid" 2>/dev/null || :; done
  for rule in $($bb seq 1 {rules}); do
   {captures['rollback'] or ':'}
  done
  snapshot rollback-$round
  echo "CS2_SWITCH rollback $round" > /dev/console
 done
 $bb touch /output/upgrade-done
 echo CS2_UPGRADE_DONE > /dev/console
) &
upgrade_pid=$!
'''


def configured_launch(a):
    script=launch()
    if a.workload_disk:
        script=script.replace('$bb dd if=/dev/zero', '$bb mount -t ext4 /dev/vda /tmp/nginx/html\n$bb dd if=/dev/zero',1)
        # Continuous application SETs reach ext4's buffered write/folio path.
        # HTTP alone can serve the small response entirely from page cache.
        script=script.replace('redis-server --bind 0.0.0.0',
            '$bb mkdir -p /tmp/nginx/html/redis\nredis-server --bind 0.0.0.0',1)
        script=script.replace('--appendonly no --daemonize yes',
            '--appendonly yes --appendfsync everysec --auto-aof-rewrite-min-size 8mb '
            '--auto-aof-rewrite-percentage 50 --daemonize yes',1)
        script=script.replace('--dir /tmp/redis --io-threads',
                              '--dir /tmp/nginx/html/redis --io-threads',1)
        script=script.replace('snapshot before',
            'redis-cli INFO persistence > /output/redis-persistence-before\nsnapshot before',1)
        script=script.replace('snapshot after',
            'redis-cli INFO persistence > /output/redis-persistence-after\nsnapshot after',1)
    if a.scope_pair:
        original='nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf\n'
        servers='''$bb mkdir -p /sys/fs/cgroup
$bb mount -t cgroup2 none /sys/fs/cgroup
for side in selected peer; do
 group=/sys/fs/cgroup/nginx-$side
 $bb mkdir -p "$group" /tmp/nginx-$side/logs
 address=10.71.0.15
 [ "$side" != peer ] || address=10.72.0.15
 $bb sed "s/listen 8080/listen $address:8080/; s@/tmp/nginx/nginx.pid@/tmp/nginx-$side/nginx.pid@" /tmp/nginx/nginx.conf > /tmp/nginx-$side/nginx.conf
 $bb sh -c 'echo 0 > "$1/cgroup.procs"; exec nginx -p "$2/" -c "$2/nginx.conf"' sh "$group" /tmp/nginx-$side
done
'''
        script=script.replace(original,servers,1)
        script=script.replace('nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit',
            'for side in selected peer; do nginx -p /tmp/nginx-$side/ -c /tmp/nginx-$side/nginx.conf -s quit; done')
    if a.package:
        captures=None
        if getattr(a,'capture_loader',False):
            from experiments.perf.attribution.applications import loader_capture_command
            captures={moment:loader_capture_command(a.package.parent.name,a.image,a.run,moment,
                '/output/tx-'+('$1-$2' if moment=='live' else '$round-$rule')+'.json',
                '$1-$2' if moment=='live' else '$round-$rule') for moment in ('before','live','rollback')}
        script=script.replace('echo CS2_NETWORK_READY > /dev/console',
            'echo CS2_NETWORK_READY > /dev/console\n'+publication_script(a.switch_rounds,a.rules,a.switch_hold,a.switch_wait,a.scope_pair,bool(a.peer_package),a.witness,a.witness_function,a.publication_diagnostic,a.measured_window,captures,getattr(a,'loader_diagnostic',False)))
        script=script.replace('snapshot after\n','wait "$upgrade_pid"\nsnapshot after\n')
    else:
        script=script.replace('echo CS2_NETWORK_READY > /dev/console',
                              '$bb touch /output/upgrade-done\necho CS2_NETWORK_READY > /dev/console')
    return observed_launch(script)


def switch_syscall_times(out):
    """Read the frozen loader's observed link-create and link-close durations."""
    rows=[]
    for path in sorted((out/'guest').glob('switch-syscalls-*.log.gz')):
        active=set()
        for line in gzip.decompress(path.read_bytes()).decode(errors='replace').splitlines():
            timing=re.search(r'<([0-9.]+)>\s*$',line)
            if not timing:continue
            created=re.search(r'bpf\(BPF_LINK_CREATE,.*\)\s*=\s*(\d+)',line)
            closed=re.search(r'close\((\d+)\)\s*=\s*0',line)
            if created:
                fd=int(created[1]);active.add(fd);operation='publish'
            elif closed and int(closed[1])in active:
                fd=int(closed[1]);active.remove(fd);operation='detach'
            else:continue
            rows.append(dict(file=path.name,operation=operation,fd=fd,
                wall_seconds=float(timing[1]),raw=line))
    (out/'switch-syscalls.json').write_text(json.dumps(rows,indent=2)+'\n')
    return rows


def paired_window_result(out,image,cycle,variant,returncode):
    row=dict(image=image,cycle=cycle,variant=variant,returncode=returncode,raw=str(out))
    path=out/'result.json.gz'
    if not path.exists():return row
    result=json.loads(gzip.decompress(path.read_bytes()))
    host=json.loads((out/'host-results.json').read_text())
    context=json.loads((out/'contention.json').read_text())
    row.update(passed=result['passed'],upgrade_executed=result['upgrade_executed'],host_load1_max=context.get('host_load1_max'),
        keys_checked=host['keys_checked'],mismatched_keys=len(host['mismatched_keys']),
        measurement_start=host['measurement_window'].get('measured_start'),
        measurement_end=host['measurement_window'].get('measured_end'),
        linked_entries=sum(t['receipt']['linked_entries']for t in result['transactions']),
        restored_entries=sum(t['receipt']['restored_entries']for t in result['transactions']),
        receipt_returncodes=json.dumps([t['receipt']['returncode']for t in result['transactions']]),
        publication_errors=sum(t['receipt']['publication_error']for t in result['transactions']),
        restoration_errors=sum(t['receipt']['restoration_error']for t in result['transactions']),
        pipeline_findings=sum(t['receipt']['pipeline_bugs']for t in result['transactions']))
    with (out/'timeline.csv').open()as stream:
        phases={}
        for value in csv.DictReader(stream):phases[value['phase']]=phases.get(value['phase'],0)+1
    row['measured_phases']=json.dumps(phases,sort_keys=True)
    for kind,side in (('http','selected'),('http','peer'),('redis','selected')):
        clients=[r for r in host['connections']if r['kind']==kind and r['side']==side]
        values=[]
        for client in clients:
            saved=json.loads(gzip.decompress((out/f"worker-{kind}-{side}-{client['worker']}.json.gz").read_bytes()))
            values.extend(value for bucket in saved['buckets'].values()for value in bucket)
        values.sort();prefix=kind+'_'+side
        row[prefix+'_requests']=sum(r['requests']for r in clients)
        row[prefix+'_rps']=row[prefix+'_requests']/host['seconds']
        row[prefix+'_p99_ms']=values[max(0,math.ceil(.99*len(values))-1)]/1e6 if values else None
        row[prefix+'_max_gap_ms']=max((r['max_response_gap_ns']for r in clients),default=0)/1e6
        row[prefix+'_switch_window_max_gap_ms']=max((r.get('switch_window_max_response_gap_ns',0)for r in clients),default=0)/1e6
        row[prefix+'_post_rollback_requests']=sum(r.get('requests_after_rollback',0)for r in clients)
    timings=switch_syscall_times(out)
    for operation in ('publish','detach'):
        values=[r['wall_seconds']for r in timings if r['operation']==operation]
        row[operation+'_syscall_max_ms']=max(values)*1000 if values else None
        row[operation+'_syscall_count']=len(values)
    return row


def run_pairs(a):
    """Alternate original-image and upstream windows on one fixed image."""
    out=a.tree/'raw/driver-upgrade'/a.run
    commands=[]
    for cycle in range(a.pairs):
        for variant in (('image','upstream')if cycle%2==0 else('upstream','image')):
            run=a.run+f'/pair-{cycle:02d}-{variant}'
            command=[sys.executable,str(Path(__file__).resolve()),'--tree',str(a.tree),
                '--applications',str(a.applications),'--run',run,'--image',a.image,
                '--seconds',str(a.seconds),'--cpus',a.cpus,'--memory-mib',str(a.memory_mib),
                '--switch-rounds','1','--switch-wait',str(a.switch_wait),
                '--switch-hold',str(a.switch_hold),'--measured-window']
            if a.map_create_package:command+=['--map-create-package',str(a.map_create_package)]
            if a.workload_disk:command+=['--workload-disk',str(a.workload_disk)]
            if a.scope_pair:command+=['--scope-pair']
            if a.loader_diagnostic:command+=['--loader-diagnostic']
            if variant=='upstream':command+=['--package',str(a.package)]
            commands.append(dict(cycle=cycle,variant=variant,run=run,argv=command))
    if a.dry_run:
        print(json.dumps(dict(image=a.image,pairs=a.pairs,arms=len(commands),seconds=a.seconds,
            commands=commands,image_build=False,compile=False)));return
    out.mkdir(parents=True,exist_ok=True)
    (out/'plan.json').write_text(json.dumps(commands,indent=2)+'\n')
    rows=[]
    for plan in commands:
        with (out/f"pair-{plan['cycle']:02d}-{plan['variant']}.worker.log").open('a')as log:
            rc=subprocess.run(plan['argv'],stdout=log,stderr=subprocess.STDOUT).returncode
        row=paired_window_result(a.tree/'raw/driver-upgrade'/plan['run'],a.image,plan['cycle'],plan['variant'],rc)
        rows.append(row)
        fields=list(dict.fromkeys(key for r in rows for key in r))
        with (out/'windows.csv').open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)
        print(json.dumps(row),flush=True)
    pairs=[]
    for cycle in range(a.pairs):
        arms={r['variant']:r for r in rows if r['cycle']==cycle}
        original,upstream=arms['image'],arms['upstream']
        clean=all(r.get('returncode')==0 and r.get('passed') for r in (original,upstream))
        clean=clean and upstream.get('upgrade_executed',False) and all(
            upstream.get(field)==0 for field in ('publication_errors','restoration_errors','pipeline_findings'))
        record=dict(image=a.image,cycle=cycle,clean=clean)
        for kind,side in (('http','selected'),('http','peer'),('redis','selected')):
            for suffix in ('rps','p99_ms'):
                key=kind+'_'+side+'_'+suffix
                record[key+'_upstream_over_image']=(upstream[key]/original[key]
                    if clean and original.get(key) else None)
        pairs.append(record)
    with (out/'pairs.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(pairs[0]));writer.writeheader();writer.writerows(pairs)
    print(json.dumps(dict(image=a.image,pairs=a.pairs,arms=len(rows),
        outer_successful_arms=sum(r.get('returncode')==0 for r in rows),
        clean_pairs=sum(r['clean']for r in pairs),raw=str(out))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree',type=Path,required=True)
    parser.add_argument('--applications',type=Path,required=True)
    parser.add_argument('--run',required=True)
    parser.add_argument('--image',choices=('native','aot'),required=True)
    parser.add_argument('--seconds',type=int,default=30)
    parser.add_argument('--cpus',default='0-3')
    parser.add_argument('--cpu',help='QEMU CPU model for fidelity controls; shared guest default when omitted')
    parser.add_argument('--package', type=Path, help='prepared whole-component candidate; no compilation')
    parser.add_argument('--peer-package', type=Path, help='second composition on the peer HTTP server')
    parser.add_argument('--workload-disk', type=Path, help='existing ext4 workload data, QEMU snapshot writes only')
    parser.add_argument('--scope-pair', action='store_true')
    parser.add_argument('--capture-loader',action='store_true',help='read exposed binding/rule/provider/reference interfaces before/live/after rollback')
    parser.add_argument('--rules', type=int, default=1)
    parser.add_argument('--switch-rounds', type=int, default=3)
    parser.add_argument('--switch-hold', type=int, default=5)
    parser.add_argument('--switch-wait', type=int, default=5)
    parser.add_argument('--witness', action='store_true', help='separate untimed hardware-body observations under application load')
    parser.add_argument('--witness-function', default='')
    parser.add_argument('--publication-diagnostic',action='store_true',
        help='untimed all-vCPU PC observations at the live boundary')
    parser.add_argument('--loader-diagnostic',action='store_true',
        help='copy the existing loader log to the serial console during cold loading')
    parser.add_argument('--map-create-package',type=Path,
        help='hold the retained approved one-line map_create version during this arm')
    parser.add_argument('--memory-mib', type=int, default=2048)
    parser.add_argument('--measured-window',action='store_true',help='keep traffic across cold load and rollback; measure thirty seconds after live')
    parser.add_argument('--pairs',type=int,default=0,help='alternating original-image/upstream windows per image')
    parser.add_argument('--retire-completed',action='store_true',help='retire successful arm launch caches; preserve all captured outputs')
    parser.add_argument('--dry-run', action='store_true')
    a=parser.parse_args()
    if a.retire_completed:
        from tools.kvm_guest import retire_launch_payload
        root=a.tree/'raw/driver-upgrade'/a.run
        if (root/'windows.csv').exists():
            with (root/'windows.csv').open()as stream:
                paths=[Path(row['raw'])/'staging/guest-guest'for row in csv.DictReader(stream)
                       if row['returncode']=='0']
        else:
            result=root/'result.json'
            saved=(json.loads(result.read_text())if result.exists()else
                   json.loads(gzip.decompress((root/'result.json.gz').read_bytes())))
            paths=[root/'staging/guest-guest']if saved['passed']else[]
        paths=[path for path in paths if path.exists()]
        if a.dry_run:print(json.dumps(dict(retire_launch_caches=list(map(str,paths)),raw_outputs_retained=True)))
        else:
            for path in paths:retire_launch_payload(path)
            print(json.dumps(dict(retired_launch_caches=len(paths),raw_outputs_retained=True)))
        return
    if a.pairs:return run_pairs(a)
    if a.dry_run:
        script=configured_launch(a)
        subprocess.run(['/bin/busybox','sh','-n'],input=script,text=True,check=True)
        print(json.dumps(dict(image=a.image,applications=str(a.applications),package=str(a.package),
            peer_package=str(a.peer_package),workload_disk=str(a.workload_disk),scope_pair=a.scope_pair,
            rules=a.rules,switch_rounds=a.switch_rounds,seconds=a.seconds,compile=False,guest=False,launch=script)))
        return
    if a.seconds <= 0: parser.error('duration must be positive')
    subprocess.run(['taskset','-cp',a.cpus,str(os.getpid())],check=True,stdout=subprocess.DEVNULL)
    out=a.tree/'raw/driver-upgrade'/a.run
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): raise ValueError('raw run already exists')
    names=['nginx','redis-server','redis-cli']
    with ThreadPoolExecutor(max_workers=3) as pool: list(pool.map(require_static_binary,[a.applications/n for n in names]))
    files={'usr/local/bin/'+n:a.applications/n for n in names}
    files.update(measurement_files(a.tree,out))
    if a.measured_window and a.package:
        from experiments.perf.attribution.applications import runtime_dependencies
        tracing={'usr/local/bin/strace':Path(shutil.which('strace'))}
        files.update(tracing);files.update(runtime_dependencies(tracing,()))
    script=configured_launch(a)
    if a.package:
        from tools.toolchain import HOME
        files['image-link']=HOME/'llvm-bpf/bin/image-link'
        for prefix,package in (('switch',a.package),('peer-switch',a.peer_package)):
            if package:
                files.update({prefix+'/'+name:Path(source) for name,source in json.loads((package/'files.json').read_text()).items()})
        if getattr(a,'capture_loader',False):
            from experiments.perf.attribution.applications import loader_capture_files
            files.update(loader_capture_files(a.tree,a.package,out,
                '/sys/fs/cgroup/nginx-selected' if a.scope_pair else 'global'))
    if a.map_create_package:
        from importlib import import_module
        case=import_module('experiments.usecases.uc1-specialized.application_cases')
        script=case.with_map_create_version(a,out,files,script)
    (out/'launch.sh').write_text(script)
    subprocess.run(['/bin/busybox','sh','-n'],input=script,text=True,check=True)
    record_inputs(a.tree,out,4,extra=[Path(__file__),out/'launch.sh',*files.values()])
    ports={}
    for name in ['selected','peer','redis','replica']:
        port=free_port()
        while port in ports.values(): port=free_port()
        ports[name]=port
    options=['-cpu',a.cpu] if a.cpu else []
    diagnostic_directory=tempfile.TemporaryDirectory(prefix='nic-publication-',dir='/var/tmp') if a.publication_diagnostic else None
    diagnostic_worker=None;diagnostic_rips=[];diagnostic_records=[];diagnostic_errors={}
    if diagnostic_directory:
        qmp=Path(diagnostic_directory.name)/'qmp.sock'
        options+=['-qmp',f'unix:{qmp},server=on,wait=off']
    if a.workload_disk:
        options+=['-drive',f'if=virtio,format=raw,file={a.workload_disk},snapshot=on']
    for side,network,mac in [('selected',71,'52:54:00:71:00:01'),('peer',72,'52:54:00:72:00:01')]:
        forward=f'hostfwd=tcp:127.0.0.1:{ports[side]}-10.{network}.0.15:8080'
        if side=='selected': forward+=f',hostfwd=tcp:127.0.0.1:{ports["redis"]}-10.71.0.15:6379'
        options+=['-netdev',f'user,id={side},net=10.{network}.0.0/24,{forward}',
                  '-device',f'virtio-net-pci,netdev={side},mac={mac}']
    observer_jit=None
    witness_directory=tempfile.TemporaryDirectory(prefix='nic-body-',dir='/var/tmp') if a.witness else None
    if a.witness:
        from tools.kvm_guest.observation import JitObservation
        from tools.aot.tasks import struct_members
        from importlib import import_module
        current_task_offset=import_module('experiments.usecases.component-composition.scoped').current_task_offset
        observer_jit=JitObservation(str(Path(witness_directory.name)/'gdb.sock'),out)
        offsets=struct_members(a.tree/'inputs/native.vmlinux',dict(task_struct=['comm','pid','tgid']))
        observer_jit.task_context=dict(percpu_offset=current_task_offset(a.tree,a.image),
            **{field+'_offset':offsets['task_struct.'+field] for field in ('comm','pid','tgid')})
        options+=['-gdb',f'unix:{observer_jit.path},server=on,wait=off']
    processes=[]; state={}; seen=bytearray(); phase_bytes=bytearray();phase_events=[]; thread=None; stop=threading.Event();started=threading.Event()
    def callback(process,data):
        nonlocal thread,diagnostic_worker
        seen.extend(data)
        phase_bytes.extend(data)
        while b'\n' in phase_bytes:
            line,_,tail=phase_bytes.partition(b'\n');phase_bytes[:]=tail
            if line.startswith(b'CS2_SWITCH '):
                fields=line.decode(errors='replace').split()
                phase_events.append(dict(host_monotonic=time.monotonic(),phase=fields[1],guest_message=line.decode(errors='replace')))
                (out/'upgrade-markers.json').write_text(json.dumps(phase_events,indent=2)+'\n')
                if diagnostic_directory and fields[1]=='live' and diagnostic_worker is None:
                    from tools.kvm_guest.rip_sampler import sample_rips
                    diagnostic_worker=threading.Thread(target=sample_rips,
                        args=(qmp,20,2,diagnostic_rips,stop),
                        kwargs=dict(interval=.1,records=diagnostic_records,diagnostics=diagnostic_errors))
                    diagnostic_worker.start()
            if observer_jit and line.startswith(b'CS2_WITNESS_BEGIN '):
                fields=line.decode().split()[1:]
                observer_jit.begin(fields)
                process.stdin.write(('CS2_WITNESS_GO '+fields[0]+' '+fields[1]+'\n').encode());process.stdin.flush()
            elif observer_jit and line.startswith(b'CS2_WITNESS_DONE '):
                fields=line.decode().split()[1:]
                observer_jit.end()
                process.stdin.write(('CS2_WITNESS_RELEASE '+' '.join(fields)+'\n').encode());process.stdin.flush()
            elif line.startswith(b'CS2_UPGRADE_DONE'):
                if observer_jit:
                    observer_jit.close()
                process.stdin.write(b'CS2_UPGRADE_COMPLETE\n');process.stdin.flush()
        if thread is None and b'CS2_NETWORK_READY' in seen:
            started.set()
            def run():
                def notify_started():
                    process.stdin.write(b'CS2_WORKLOAD_START\n');process.stdin.flush()
                def finish_window():
                    process.stdin.write(b'CS2_MEASUREMENT_DONE\n');process.stdin.flush()
                try: state['report']=host_workload(out,ports,a.applications,a.seconds,processes,stop,phase_events,notify_started,
                    a.measured_window,bool(a.package),finish_window,a.switch_hold)
                except Exception as error:
                    state['error']=repr(error); (out/'host-error.json').write_text(json.dumps(state)+'\n')
                finally:
                    try: process.stdin.write(b'CS2_NETWORK_FINISH\n'); process.stdin.flush()
                    except (OSError,ValueError): pass
            thread=threading.Thread(target=run,daemon=True);thread.start()
        del seen[:-128]
    observer=threading.Thread(target=observe_host,args=(out,[],started,stop))
    observer.start()
    try:
        guest(out/'staging',out,a.tree/'inputs'/(a.image+'.bzImage'),files,script,'guest',
              memory_mib=a.memory_mib,cpus=4,timeout_seconds=max(180,a.seconds+120),on_serial=callback,
              extra_qemu_args=options,retire_staging=True,staging_root=out/'staging')
    finally:
        stop.set()
        if diagnostic_worker:diagnostic_worker.join()
        if diagnostic_directory:
            (out/'publication-samples.json').write_text(json.dumps(dict(rips=diagnostic_rips,
                records=diagnostic_records,diagnostics=diagnostic_errors),indent=2)+'\n')
            diagnostic_directory.cleanup()
        observer.join()
        if observer_jit:
            observer_jit.save()
        if witness_directory:witness_directory.cleanup()
        (out/'contention.json').write_text(json.dumps(contention_metrics(out,run=out/'guest'),indent=2)+'\n')
        if thread: thread.join(timeout=60)
        for process,log in processes:
            if process.poll() is None:
                print('CS2 stopping owned replica PID', process.pid, flush=True)
                process.terminate()
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait(timeout=5)
            log.close()
        if thread and thread.is_alive():
            state['error'] = 'host workload thread did not stop'
            (out/'host-error.json').write_text(json.dumps(state, default=str)+'\n')
    if state.get('error') or not state.get('report',{}).get('passed'): raise ValueError('CS2 network baseline failed; raw retained')
    if gzip.decompress((out/'guest/complete.gz').read_bytes()).strip()!=b'baseline-complete': raise ValueError('guest incomplete')
    devices={}
    for side in ('selected','peer'):
        driver=gzip.decompress((out/f'guest/{side}-driver-after.gz').read_bytes()).decode()
        if not driver.rstrip().endswith('/virtio_net'): raise ValueError('traffic was not on virtio-net')
        counters={phase:dict((key,int(value)) for key,value in (line.split() for line in gzip.decompress((out/f'guest/{side}-counters-{phase}.gz').read_bytes()).decode().splitlines())) for phase in ('before','after')}
        delta={key:counters['after'][key]-counters['before'][key] for key in counters['before']}
        if min(delta['rx_packets'],delta['tx_packets'])<=0: raise ValueError('virtio device traffic absent')
        device={phase:gzip.decompress((out/f'guest/{side}-device-{phase}.gz').read_bytes()).decode().strip() for phase in ('before','after')}
        if device['before'] != device['after']: raise ValueError('device identity changed')
        devices[side]=dict(driver=driver.strip(),device=device['after'],counters=counters,delta=delta)
    transactions=[]
    for path in sorted((out/'guest').glob('tx-*.json.gz')):
        transactions.append(dict(file=path.name,receipt=json.loads(gzip.decompress(path.read_bytes()))))
    executed=any(r['receipt'].get('publication_attempted') and
                 (r['receipt'].get('linked_entries',0) or r['receipt'].get('linked_operations',0))
                 for r in transactions)
    result=dict(baseline_only=not bool(a.package),upgrade_requested=bool(a.package),
                upgrade_executed=bool(executed),transactions=transactions,phase_events=phase_events,
                phase_scope='host-received serial notifications; transition bins retained; not exact guest switch instants',
                rule_count_requested=a.rules if a.package else 0,
                untimed_body_observer=a.witness,
                passed=True,raw=str(out),devices=devices,
                host_affinity=sorted(os.sched_getaffinity(0)),affinity_contract='shared pool inherited by QEMU, replica and host workers')
    if a.measured_window:
        (out/'result.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()))
        print(json.dumps({key:result[key]for key in ('passed','baseline_only','upgrade_executed','raw')}))
    else:
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result))


if __name__=='__main__': main()
