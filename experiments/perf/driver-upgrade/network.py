"""CS2 workload readiness over real virtio NICs; no driver upgrade is executed."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import http.client
import json
import math
import os
from pathlib import Path
import socket
import statistics
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.perf.attribution.applications import SETUP, require_static_binary
from experiments.perf.attribution.run import record_inputs
from tools.kvm_guest import guest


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
        while not stop.is_set() and time.monotonic() < window['end']:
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
            bucket = int((time.monotonic()-window['start']))
            result['buckets'].setdefault(bucket, []).append(done-start)
            result['max_response_gap_ns'] = max(result['max_response_gap_ns'], done-previous)
            previous = done; result['requests'] += 1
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


def host_workload(out, ports, applications, seconds, processes, stop):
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
        window = {}
        def start_window():
            start = time.monotonic(); window.update(start=start, end=start+seconds)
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
                    writer.writerow((kind,side,second,'measurement' if second<seconds else 'drain',len(values),statistics.median(values)/1e6 if values else '',
                        values[max(0,math.ceil(.99*len(values))-1)]/1e6 if values else '',max(values)/1e6 if values else ''))
        for r in results: r.pop('buckets'); r.pop('expected')
        report = dict(baseline_only=True, upgrade_executed=False, passed=passed, seconds=seconds,
            ports=ports, connections=results, errors=errors, startup_error=startup_error,
            late_completions=sum(len(v) for key,v in timeline.items() if key[2]>=seconds), keys_checked=len(keys), mismatched_keys=mismatches,
            replication_sync_delta=sync_delta, replica_before=replication_before, replica_after=replication_after,
            http_continuity_failures=sum(bool(r['errors']) for r in results if r['kind']=='http'))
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
read command < /dev/ttyS0
[ "$command" = CS2_NETWORK_FINISH ]
snapshot after
redis-cli info replication > /output/master-final-replication
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit
redis-cli shutdown nosave
echo baseline-complete > /output/complete
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree',type=Path,required=True)
    parser.add_argument('--applications',type=Path,required=True)
    parser.add_argument('--run',required=True)
    parser.add_argument('--image',choices=('native','aot'),required=True)
    parser.add_argument('--seconds',type=int,default=30)
    parser.add_argument('--cpus',default='0-3')
    parser.add_argument('--cpu',help='QEMU CPU model for fidelity controls; shared guest default when omitted')
    a=parser.parse_args()
    if a.seconds <= 0: parser.error('duration must be positive')
    subprocess.run(['taskset','-cp',a.cpus,str(os.getpid())],check=True,stdout=subprocess.DEVNULL)
    out=a.tree/'raw/driver-upgrade'/a.run
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): raise ValueError('raw run already exists')
    names=['nginx','redis-server','redis-cli']
    with ThreadPoolExecutor(max_workers=3) as pool: list(pool.map(require_static_binary,[a.applications/n for n in names]))
    files={'usr/local/bin/'+n:a.applications/n for n in names}
    script=launch(); (out/'launch.sh').write_text(script)
    subprocess.run(['/bin/busybox','sh','-n'],input=script,text=True,check=True)
    record_inputs(a.tree,out,4,extra=[Path(__file__),out/'launch.sh',*files.values()])
    ports={}
    for name in ['selected','peer','redis','replica']:
        port=free_port()
        while port in ports.values(): port=free_port()
        ports[name]=port
    options=['-cpu',a.cpu] if a.cpu else []
    for side,network,mac in [('selected',71,'52:54:00:71:00:01'),('peer',72,'52:54:00:72:00:01')]:
        forward=f'hostfwd=tcp:127.0.0.1:{ports[side]}-10.{network}.0.15:8080'
        if side=='selected': forward+=f',hostfwd=tcp:127.0.0.1:{ports["redis"]}-10.71.0.15:6379'
        options+=['-netdev',f'user,id={side},net=10.{network}.0.0/24,{forward}',
                  '-device',f'virtio-net-pci,netdev={side},mac={mac}']
    processes=[]; state={}; seen=bytearray(); thread=None; stop=threading.Event()
    def callback(process,data):
        nonlocal thread
        seen.extend(data)
        if thread is None and b'CS2_NETWORK_READY' in seen:
            def run():
                try: state['report']=host_workload(out,ports,a.applications,a.seconds,processes,stop)
                except Exception as error:
                    state['error']=repr(error); (out/'host-error.json').write_text(json.dumps(state)+'\n')
                finally:
                    try: process.stdin.write(b'CS2_NETWORK_FINISH\n'); process.stdin.flush()
                    except (OSError,ValueError): pass
            thread=threading.Thread(target=run,daemon=True);thread.start()
        del seen[:-128]
    try:
        guest(out/'staging',out,a.tree/'inputs'/(a.image+'.bzImage'),files,script,'guest',
              memory_mib=2048,cpus=4,timeout_seconds=max(180,a.seconds+120),on_serial=callback,
              extra_qemu_args=options,retire_staging=True)
    finally:
        stop.set()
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
    result=dict(baseline_only=True,upgrade_executed=False,passed=True,raw=str(out),devices=devices,
                host_affinity=sorted(os.sched_getaffinity(0)),affinity_contract='shared pool inherited by QEMU, replica and host workers')
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__': main()
