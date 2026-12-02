"""Continuous HTTP/Redis traffic over real virtio NICs and component versions."""
import argparse
import bisect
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
from tools.eval.workloads.applications import SETUP, require_static_binary, measurement_files, observed_launch
from tools.eval.workloads.attribution import record_inputs
from tools.kvm_guest import guest
from runtime.measure.host_contention import observe_host, contention_metrics, loader_progress_script, host_snapshot


SOCKET_STATE = r'''import ctypes,json,os,pathlib,socket,time
lib=ctypes.CDLL(None,use_errno=True);lib.syscall.restype=ctypes.c_long
rows=[];errors=[]
for root in pathlib.Path('/proc').glob('[0-9]*'):
    try:
        comm=(root/'comm').read_text().strip()
        if comm not in ('nginx','redis-server'):continue
        pid=int(root.name);pidfd=lib.syscall(434,pid,0)
        if pidfd<0:raise OSError(ctypes.get_errno(),'pidfd_open')
        try:
            for path in (root/'fd').iterdir():
                try:
                    if not os.readlink(path).startswith('socket:'):continue
                    fd=lib.syscall(438,pidfd,int(path.name),0)
                    if fd<0:raise OSError(ctypes.get_errno(),'pidfd_getfd')
                    with socket.socket(fileno=fd)as sock:
                        if sock.family not in (socket.AF_INET,socket.AF_INET6):continue
                        row=dict(pid=pid,comm=comm,fd=int(path.name),local=sock.getsockname(),
                            listener=bool(sock.getsockopt(socket.SOL_SOCKET,socket.SO_ACCEPTCONN)),
                            congestion=sock.getsockopt(socket.IPPROTO_TCP,socket.TCP_CONGESTION,16).split(b'\0')[0].decode())
                        try:row['peer']=sock.getpeername()
                        except OSError:pass
                        rows.append(row)
                except OSError as error:errors.append(dict(pid=pid,fd=path.name,error=str(error)))
        finally:os.close(pidfd)
    except OSError as error:errors.append(dict(process=root.name,error=str(error)))
print(json.dumps(dict(monotonic_ns=time.monotonic_ns(),sockets=rows,errors=errors)))
'''


def benchmark_source(applications,name,url):
    """Retain official benchmark source in the one canonical application base."""
    import tarfile,urllib.request
    source=applications/('_build/'+name);source.mkdir(parents=True,exist_ok=True)
    archive=source.parent/(name+'-source.tar.gz')
    if not archive.exists():urllib.request.urlretrieve(url,archive)
    with tarfile.open(archive)as contents:
        for member in contents:
            _,separator,name=member.name.partition('/')
            if not separator or not name or not member.isfile():continue
            target=source/name;target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():
                with contents.extractfile(member)as data,target.open('wb')as destination:shutil.copyfileobj(data,destination)
                target.chmod(member.mode)
    return source


def prepare_neper(applications,dry_run=False):
    """Build the official TCP stream benchmark in the one canonical app base."""
    revision='c1419ebdd26ab934e2391da6a89c7323adb4b4fb'
    url='https://codeload.github.com/google/neper/tar.gz/'+revision
    if dry_run:
        print(json.dumps(dict(source=str(applications/'_build/neper'),upstream=url,target='tcp_stream',kernel_build=False)));return
    source=benchmark_source(applications,'neper',url)
    subprocess.run(['make','-C',str(source),'-j'+str(os.cpu_count()or 1),'LDFLAGS=-static','tcp_stream'],check=True)
    shutil.copy2(source/'tcp_stream',applications/'tcp_stream')
    print(json.dumps(dict(revision=revision,binary=str(applications/'tcp_stream'),kernel_build=False)))


def prepare_libmicro(applications,dry_run=False):
    revision='f5dbb6e036398048f079c989e214a6d72aaa9aba'
    url='https://codeload.github.com/rzezeski/libMicro/tar.gz/'+revision
    if dry_run:
        print(json.dumps(dict(source=str(applications/'_build/libmicro'),upstream=url,target='pwrite',kernel_build=False)));return
    source=benchmark_source(applications,'libmicro',url);build=source/'bin-linux';build.mkdir(exist_ok=True)
    subprocess.run(['make','-C',str(build),'-f','../Makefile.Linux','-j'+str(os.cpu_count()or 1),
                    'CFLAGS=-O2 -static','LM_VSN_HASH='+revision,'pwrite'],check=True)
    shutil.copy2(build/'pwrite',applications/'libmicro-pwrite')
    print(json.dumps(dict(revision=revision,binary=str(applications/'libmicro-pwrite'),kernel_build=False)))


def prepare_udp_hash4(applications,dry_run=False):
    revision='eb25ff37449b900473f2c1562e5271ccf4ae9f9f'
    url='https://raw.githubusercontent.com/shardulsdk-mpiric/linux/'+revision+'/tools/testing/selftests/net/udp_hash4_bench.c'
    source=applications/'_build/udp-hash4/udp_hash4_bench.c';binary=applications/'udp-hash4-bench'
    if dry_run:
        print(json.dumps(dict(upstream=url,source=str(source),binary=str(binary),kernel_build=False)));return
    import urllib.request
    source.parent.mkdir(parents=True,exist_ok=True)
    if not source.exists():urllib.request.urlretrieve(url,source)
    subprocess.run(['gcc','-O2','-static','-o',str(binary),str(source)],check=True)
    print(json.dumps(dict(revision=revision,binary=str(binary),kernel_build=False)))


def segment_windows(events):
    windows={}
    for event in events:
        if event['phase']not in ('segment_begin','segment_end'):continue
        row=windows.setdefault(event['segment'],dict(segment=event['segment'],variant=event['variant']))
        row[event['phase'].split('_')[1]]=event
    return [windows[key]for key in sorted(windows)]


def group_segments(observations,events):
    windows=[r for r in segment_windows(events)if 'begin'in r and'end'in r]
    starts=[r['begin']['host_monotonic'] for r in windows];result={}
    for start,done in observations:
        index=bisect.bisect_right(starts,start/1e9)-1
        if index>=0 and start/1e9<windows[index]['end']['host_monotonic']:
            result.setdefault(str(windows[index]['segment']),[]).append((start,done))
    return result


def merge_stream_progress(current,record):
    """Join complete serial observations; missing final export stays missing."""
    current.update(record.get('controller',{}))
    step=record.get('step')
    if step is not None:
        rows={row['index']:row for row in current.get('steps',[])}
        rows[step['index']]=dict(rows.get(step['index'],{}),**step)
        current['steps']=[rows[index]for index in sorted(rows)]
    return current


def adjacent_metrics(rows):
    """Standard ratios retain arbitrary observed window labels."""
    left,right=rows
    result=dict(left_variant=left['variant'],right_variant=right['variant'])
    for source,target in [('throughput','throughput_right_over_left'),('p99_ms','p99_right_over_left'),('median_ms','median_right_over_left')]:
        a,b=left.get(source),right.get(source)
        result[target]=float(b)/float(a)if a not in(None,'',0,'0')and b not in(None,'')else None
    return result


def within_boot_results(out,clients,events,switches,requested_seconds=30):
    """Keep every planned segment and all adjacent pairs, including missing data."""
    windows={r['segment']:r for r in segment_windows(events)};rows=[];pairs=[]
    host_samples=[json.loads(line)for line in(out/'host-contention.jsonl').read_text().splitlines()]
    series=[('http','selected'),('http','peer'),('redis','selected')]
    if any(r['kind']=='redis-get'for r in clients):series.append(('redis-get','selected'))
    for index in range(switches+1):
        window=windows.get(index,{});begin=window.get('begin',{});end=window.get('end',{})
        seconds=end.get('host_monotonic',0)-begin.get('host_monotonic',0)if begin and end else None
        a,b=begin.get('snapshot',{}),end.get('snapshot',{})
        first={r['tid']:r for r in a.get('vcpus',[])if 'schedstat'in r}
        delays=[r['schedstat'][1]-first[r['tid']]['schedstat'][1]for r in b.get('vcpus',[])
                if r['tid']in first and'schedstat'in r]
        context=dict(segment=index,variant=window.get('variant','upstream'if index%2 else'image'),
            observed=bool(begin and end),requested_seconds=requested_seconds,seconds=seconds,host_load1_begin=a.get('loadavg','').split(' ')[0],
            host_load1_end=b.get('loadavg','').split(' ')[0],vcpu_wait_ms=sum(delays)/1e6 if delays else None,
            readable_vcpus=len(delays),begin_host_ns=int(begin['host_monotonic']*1e9)if begin else None,
            end_host_ns=int(end['host_monotonic']*1e9)if end else None)
        loads=[float(r['loadavg'].split()[0])for r in host_samples if 'loadavg'in r and begin and end and
               begin['host_monotonic']<=r['monotonic_ns']/1e9<=end['host_monotonic']]
        context.update(host_load1_max=max(loads)if loads else None,host_samples=len(loads))
        for kind,side in series:
            samples=[value for r in clients if r['kind']==kind and r['side']==side
                     for value in r.get('segment_samples',{}).get(str(index),[])]
            latencies=sorted(done-start for start,done in samples)
            rows.append(dict(**context,application=kind,side=side,requests=len(samples)if seconds else None,
                throughput=len(samples)/seconds if seconds else None,
                p99_ms=latencies[math.ceil(.99*len(latencies))-1]/1e6 if latencies else None,
                median_ms=statistics.median(latencies)/1e6 if latencies else None,
                max_ms=max(latencies)/1e6 if latencies else None,
                completions_after_end=sum(done/1e9>end['host_monotonic']for _,done in samples)if end else None))
    for index in range(switches):
        for kind,side in series:
            adjacent=[r for r in rows if r['segment']in (index,index+1)and r['application']==kind and r['side']==side]
            arms={r['variant']:r for r in adjacent};image,upstream=arms.get('image'),arms.get('upstream')
            pairs.append(dict(**adjacent_metrics(adjacent),pair=index,left_segment=index,right_segment=index+1,
                order='-'.join(r['variant']for r in adjacent),application=kind,side=side,
                throughput_upstream_over_image=upstream['throughput']/image['throughput']if image and upstream and image['throughput']and upstream['throughput']is not None else None,
                p99_upstream_over_image=upstream['p99_ms']/image['p99_ms']if image and upstream and image['p99_ms']and upstream['p99_ms']is not None else None))
    for name,data in [('segments',rows),('adjacent-pairs',pairs)]:
        with(out/(name+'.csv')).open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=list(data[0])if data else["pair"]);writer.writeheader();writer.writerows(data)
    summary=dict(planned_segments=switches+1,observed_complete_segments=sum('begin'in r and'end'in r for r in windows.values()),
        planned_adjacent_pairs=switches,ratios={},scope='Adjacent pairs share segments; not independent replicates. Requests are assigned by issue time and late completions retained. Host-received UART boundaries have scheduling uncertainty.')
    for kind,side in series:
        for metric in ['throughput_upstream_over_image','p99_upstream_over_image']:
            values=[r[metric]for r in pairs if r['application']==kind and r['side']==side and r[metric]is not None]
            summary['ratios'][kind+'_'+side+'_'+metric]=dict(observed=len(values),median=statistics.median(values)if values else None,min=min(values)if values else None,max=max(values)if values else None)
    (out/'within-boot-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def within_boot_libmicro_results(out,events,workload='libmicro'):
    """Report official invocation medians without assigning cross-window work."""
    metric='usecs_per_call'if workload=='libmicro'else'packets_per_second'
    windows=[w for w in segment_windows(events)if 'begin'in w and'end'in w];rows=[]
    source=out/('guest/segment-'+workload+'.jsonl.gz')
    if source.exists():
        for line in gzip.decompress(source.read_bytes()).decode().splitlines():
            invocation=json.loads(line);index=invocation['iteration']
            path=out/('guest/'+workload+'-'+str(index)+'.txt.gz')
            text=gzip.decompress(path.read_bytes()).decode()if path.exists()else''
            match=next((line.split()for line in text.splitlines()if line.startswith('pwrite_u1k ')),None)
            value=float(match[3])if match else None;samples=int(match[4])if match else None
            if workload=='udp-hash4':
                found=re.search(r'elapsed=([0-9.]+)s\s+([0-9]+) pps',text)
                value=float(found[2])if found else None;samples=None
            diagnostic=out/('guest/'+workload+'-'+str(index)+'.stderr.gz')
            diagnostic_text=gzip.decompress(diagnostic.read_bytes()).decode()if diagnostic.exists()else''
            overlaps=[];contained=None
            for w in windows:
                begin=w['begin']['guest_monotonic_ns'];end=w['end']['guest_monotonic_ns']
                overlap=max(0,min(end,invocation['end_ns'])-max(begin,invocation['begin_ns']))
                if overlap:overlaps.append(dict(segment=w['segment'],overlap_ns=overlap))
                if begin<=invocation['begin_ns']and invocation['end_ns']<=end:contained=w
            rows.append(dict(iteration=index,begin_ns=invocation['begin_ns'],end_ns=invocation['end_ns'],
                returncode=invocation['returncode'],**{metric:value},samples=samples,stderr_nonempty=bool(diagnostic_text.strip()),
                segment=contained['segment']if contained else None,variant=contained['variant']if contained else None,
                overlaps=json.dumps(overlaps),raw=str(path)))
    if rows:
        with(out/(workload+'-invocations.csv')).open('w')as stream:
            writer=csv.DictWriter(stream,list(rows[0]));writer.writeheader();writer.writerows(rows)
    summary=[]
    for w in windows:
        values=[r[metric]for r in rows if r['segment']==w['segment']and r[metric]is not None]
        summary.append(dict(segment=w['segment'],variant=w['variant'],contained_invocations=len(values),
            **{'median_invocation_'+metric:statistics.median(values)if values else None,
               'min_invocation_'+metric:min(values)if values else None,'max_invocation_'+metric:max(values)if values else None}))
    if summary:
        with(out/(workload+'-segments.csv')).open('w')as stream:
            writer=csv.DictWriter(stream,list(summary[0]));writer.writeheader();writer.writerows(summary)
    return dict(invocations=len(rows),not_fully_contained=sum(r['segment']is None for r in rows),
                errors=sum(r['returncode']!=0 for r in rows),windows=summary,
                metric='Median of official invocation '+metric+'; crossing invocations retained separately')


def within_boot_guest_results(out,events,*,include_build=True):
    """Add the same libbpf task and pgbench transaction logs to segment rows."""
    path=out/'segments.csv'
    with path.open()as stream:rows=list(csv.DictReader(stream))
    windows=segment_windows(events);groups={};parse_errors=[]
    guest=out/'guest'
    logs=[p for p in guest.glob('segment-pgbench.*.gz')
          if all(part.isdecimal()for part in p.name[len('segment-pgbench.'):-len('.gz')].split('.'))]
    available={'postgres':bool(logs)}
    if include_build:available['build']=(guest/'segment-builds.jsonl.gz').exists()
    applications=('postgres','build')if include_build else('postgres',)
    for source in logs:
        with gzip.open(source,'rt')as stream:
            for line_number,line in enumerate(stream,1):
                fields=line.split()
                try:stamp=int(fields[4])*10**9+int(fields[5])*1000;latency=float(fields[2])/1000
                except (ValueError,IndexError):parse_errors.append(dict(file=source.name,line=line_number,text=line.strip()));continue
                for window in windows:
                    if 'begin'in window and'end'in window and window['begin']['guest_realtime_ns']<=stamp<window['end']['guest_realtime_ns']:
                        groups.setdefault(('postgres',window['segment']),[]).append(latency);break
    source=guest/'segment-builds.jsonl.gz'
    if source.exists():
        with gzip.open(source,'rt')as stream:
            for line in stream:
                build=json.loads(line)
                for window in windows:
                    if 'begin'in window and'end'in window and window['begin']['guest_monotonic_ns']<=build['begin_ns']<window['end']['guest_monotonic_ns']:
                        groups.setdefault(('build',window['segment']),[]).append(build['metrics']['wall_ns']/1e6);break
    for application in applications:
        for index in range(max((int(r['segment'])for r in rows),default=-1)+1):
            reference=next(r for r in rows if int(r['segment'])==index)
            row={key:value for key,value in reference.items()if key not in ['requests','throughput','p99_ms','median_ms','max_ms','completions_after_end']}
            values=sorted(groups.get((application,index),[]));seconds=float(reference['seconds'])if reference['seconds']else None
            if not include_build and application=='postgres':
                window=next((w for w in windows if w['segment']==index),{})
                seconds=(window['end']['guest_realtime_ns']-window['begin']['guest_realtime_ns'])/1e9 if 'begin'in window and'end'in window else None
                row['seconds']=seconds
            row.update(application=application,side='selected',requests=len(values)if seconds and available[application] else None,
                throughput=len(values)/seconds if seconds and available[application] else None,p99_ms=values[math.ceil(.99*len(values))-1]if values else None,
                median_ms=statistics.median(values)if values else None,max_ms=max(values)if values else None,completions_after_end=None)
            rows.append(row)
    with path.open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    pairs=[]
    for index in range(max((int(r['segment'])for r in rows),default=0)):
        for application in applications:
            adjacent=[r for r in rows if int(r['segment'])in(index,index+1)and r['application']==application]
            arms={r['variant']:r for r in adjacent};image,upstream=arms.get('image'),arms.get('upstream')
            pairs.append(dict(**adjacent_metrics(adjacent),pair=index,left_segment=index,right_segment=index+1,order='-'.join(r['variant']for r in adjacent),
                application=application,side='selected',throughput_upstream_over_image=upstream['throughput']/image['throughput']if image and upstream and image['throughput']else None,
                p99_upstream_over_image=upstream['p99_ms']/image['p99_ms']if image and upstream and image['p99_ms']and upstream['p99_ms']is not None else None,
                median_upstream_over_image=upstream['median_ms']/image['median_ms']if image and upstream and image['median_ms']and upstream['median_ms']is not None else None))
    with(out/'guest-adjacent-pairs.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(pairs[0])if pairs else["pair"]);writer.writeheader();writer.writerows(pairs)
    (out/'guest-segment-observations.json').write_text(json.dumps(dict(parse_errors=parse_errors,
        transaction_logs=[p.name for p in logs],missing_log_populations=[key for key,value in available.items()if not value],
        assignment='pgbench logged realtime timestamps; builds by guest monotonic start, entire task duration retained',
        build_force='make --always-make in the one guest output directory; no output cleaning'if include_build else None),indent=2)+'\n')
    summary=json.loads((out/'within-boot-summary.json').read_text())
    for application in applications:
        for metric in ['throughput_upstream_over_image','p99_upstream_over_image','median_upstream_over_image']:
            values=[r[metric]for r in pairs if r['application']==application and r[metric]is not None]
            summary['ratios'][application+'_'+metric]=dict(observed=len(values),median=statistics.median(values)if values else None,min=min(values)if values else None,max=max(values)if values else None)
    summary['guest_log_parse_errors']=len(parse_errors)
    (out/'within-boot-summary.json').write_text(json.dumps(summary,indent=2)+'\n')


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
    observations=[]
    http_bytes=window.get('http_response_bytes',4096)
    redis_bytes=window.get('redis_value_bytes',256)
    redis_keys=window.get('redis_key_count',1000)
    try:
        if kind == 'http':
            client = http.client.HTTPConnection('127.0.0.1', port, timeout=30)
            client.connect(); original_socket = client.sock
            client.request('GET', '/', headers={'Connection':'keep-alive'})
            response = client.getresponse(); body = response.read()
            identity = response.getheader('X-CS2-Connection')
            if response.status != 200 or body != b'x'*http_bytes or not identity or response.will_close:
                raise ValueError('HTTP warmup/keep-alive contract failed')
            result.update(server_connection=identity, local_endpoint=client.sock.getsockname())
        else:
            client = Redis(port)
            result['local_endpoint']=client.socket.getsockname()
            if client.command('PING') != b'PONG': raise ValueError('Redis warmup failed')
            if kind=='redis-get':result['expected']={f'cs2:read:{index}:{i}':('r'*redis_bytes).encode()for i in range(redis_keys)}
        barrier.wait(timeout=30)
        previous = time.perf_counter_ns()
        while not stop.is_set() and (window.get('continuous') or time.monotonic() < window['end']):
            start = time.perf_counter_ns()
            if kind == 'http':
                client.request('GET', '/', headers={'Connection':'keep-alive'})
                response = client.getresponse(); body = response.read()
                current_identity=response.getheader('X-CS2-Connection')
                if (response.status != 200 or body != b'x'*http_bytes or response.will_close or
                    current_identity != identity or client.sock is not original_socket):
                    result['http_failure']=dict(status=response.status,body_bytes=len(body),
                        body_matches_expected=body==b'x'*http_bytes,will_close=response.will_close,
                        expected_connection=identity,observed_connection=current_identity,
                        same_socket=client.sock is original_socket)
                    raise ValueError('HTTP connection identity or payload changed')
            elif kind=='redis-get':
                key=f'cs2:read:{index}:{result["requests"]%redis_keys}'
                if client.command('GET',key)!=b'r'*redis_bytes:raise ValueError('Redis GET payload changed')
            else:
                sequence = result['requests']
                key = f'cs2:writer:{index}:{sequence % redis_keys}'
                value = (f'{index}:{sequence}:'+('v'*redis_bytes)).encode()
                if client.command('SET', key, value) != b'OK': raise ValueError('Redis SET failed')
                result['expected'][key] = value
            done = time.perf_counter_ns()
            if window.get('congestion') and done/1e9>=window.get('measured_end',float('inf')):
                window.setdefault('drained',{})[f'{kind}-{side}-{index}']=done
            if window.get('measured_window'):observations.append((start,done))
            bucket = int((time.monotonic()-window['start']))
            result['buckets'].setdefault(bucket, []).append(done-start)
            result['max_response_gap_ns'] = max(result['max_response_gap_ns'], done-previous)
            previous = done; result['requests'] += 1
        if window.get('measured_window') and not window.get('segmented'):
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
        if kind == 'redis':
            result['replicas_acknowledging'] = client.command('WAIT', 1, 10000)
            if result['replicas_acknowledging'] != 1: raise ValueError('replica did not acknowledge writes')
    except Exception as error:
        result['errors'].append(dict(type=type(error).__name__, detail=str(error), host_monotonic=time.monotonic()))
        barrier.abort()
    finally:
        # Failures retain every completed request already observed. The
        # failure stays a failure; a lost prefix must not become zero traffic.
        if window.get('segmented'):
            result['segment_samples']=group_segments(observations,window['events'])
        if window.get('measured_window'):
            raw=out/f'latencies-{kind}-{side}-{index}.json.gz'
            raw.write_bytes(gzip.compress(json.dumps(observations).encode()))
            result['raw_latencies']=raw.name
        if window.get('congestion'):window.setdefault('finished_workers',{})[f'{kind}-{side}-{index}']=time.perf_counter_ns()
        if client:
            try: client.close()
            except OSError: pass
        (out/f'worker-{kind}-{side}-{index}.json.gz').write_bytes(gzip.compress(json.dumps(result,default=lambda value:value.decode()).encode()))
    return result


def congestion_results(out, connections, window, seconds):
    """Issue-time windows; retain late completions and all raw samples."""
    begin=window.get('initial_start')
    spans=[('image',begin,begin+seconds if begin is not None else None),
           ('upstream-nginx',window.get('measured_start'),window.get('measured_end')),
           ('restored-image',window.get('rollback_at'),window.get('end'))]
    samples={kind:[]for kind in ('http','redis','redis-get')}
    for connection in connections:
        samples[connection['kind']].extend(json.loads(gzip.decompress((out/connection['raw_latencies']).read_bytes())))
    rows=[]
    for phase,start,end in spans:
        for operation,kinds in [('nginx',('http',)),('redis',('redis','redis-get')),
                                ('redis-set',('redis',)),('redis-get',('redis-get',))]:
            values=sorted((done-issued)/1e6 for kind in kinds for issued,done in samples[kind]
                          if start is not None and end is not None and start<=issued/1e9<end)
            duration=end-start if start is not None and end is not None else None
            rows.append(dict(phase=phase,operation=operation,start=start,end=end,seconds=duration,
                requests=len(values),rps=len(values)/duration if duration and duration>0 else None,
                p99_ms=values[max(0,math.ceil(.99*len(values))-1)]if values else None,
                completions_after_end=sum(start<=issued/1e9<end and done/1e9>=end for kind in kinds for issued,done in samples[kind])if start is not None and end is not None else None,
                errors=sum(len(c['errors'])for c in connections if c['kind']in kinds and(not window.get('fresh_phase_connections')or c.get('phase')==phase)),
                error_scope='whole connection lifetime; raw error timestamps retained'))
    with (out/'congestion-windows.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    return rows


def fresh_congestion_workers(out, ports, seconds, stop, events, started, measured, config, phase_started=None):
    """New measured sockets in each phase; retain each connection's full checks."""
    results=[];overall=dict(fresh_phase_connections=True,probe_errors=[])
    def phase(name):
        folder=out/('phase-'+name);folder.mkdir()
        window=dict(measured_window=True,continuous=False,segmented=False,congestion=True,
                    rollback_at=overall.get('restoration_marker_at',float('inf')),
                    **{k:config[k]for k in ('http_response_bytes','redis_value_bytes','redis_key_count')})
        def begin():
            if phase_started:phase_started(name)
            now=time.monotonic();window.update(start=now,end=now+seconds,
                measured_start=now,measured_end=now+seconds)
            if name=='image' and started:started()
        barrier=threading.Barrier(17,action=begin)
        with ThreadPoolExecutor(max_workers=16)as pool:
            futures=[pool.submit(worker,'http',side,ports[side],i,barrier,window,stop,folder)
                     for side in ('selected','peer')for i in range(4)]
            futures += [pool.submit(worker,kind,'selected',ports['redis'],i,barrier,window,stop,folder)
                        for kind in ('redis','redis-get')for i in range(4)]
            try:barrier.wait(timeout=30)
            except threading.BrokenBarrierError:
                overall.setdefault('startup_errors',[]).append(name)
                window.setdefault('start',time.monotonic());window.setdefault('end',window['start'])
                if name=='image'and started:started()
            rows=[future.result()for future in futures]
        overall.setdefault('start',window['start'])
        for row in rows:
            row['phase']=name;row['raw_latencies']=str(Path(folder.name)/row['raw_latencies'])
        results.extend(rows)
        return window
    def event(name):
        while not stop.is_set():
            found=next((e for e in events if e['phase']==name),None)
            if found:return found
            time.sleep(.01)
    before=phase('image');overall['initial_start']=before['start']
    live=event('live')
    if live is None:return results,overall,'guest stopped before publication'
    overall['publication_marker_at']=live['host_monotonic']
    candidate=phase('upstream-nginx')
    overall.update(measured_start=candidate['start'],measured_end=candidate['end'],
                   measurement_drained_at=time.monotonic())
    probes=[];clients=[];notified=False
    try:
        for side in ('selected','peer'):
            client=http.client.HTTPConnection('127.0.0.1',ports[side],timeout=30)
            clients.append(client);client.request('GET','/',headers={'Connection':'keep-alive'})
            response=client.getresponse();body=response.read()
            if response.status!=200 or body!=b'x'*config['http_response_bytes']:
                raise ValueError('untimed HTTP probe payload changed')
        peer=Redis(ports['redis']);clients.append(peer)
        if peer.command('PING')!=b'PONG':raise ValueError('untimed Redis probe failed')
        if measured:measured()
        notified=True
        while not stop.is_set()and not any(e['phase']=='rollback'for e in events):
            for side,client in zip(('selected','peer'),clients[:2]):
                client.request('GET','/',headers={'Connection':'keep-alive'})
                response=client.getresponse();body=response.read()
                probes.append(dict(service='http',side=side,host_monotonic=time.monotonic(),
                    local_endpoint=client.sock.getsockname(),status=response.status,bytes=len(body)))
                if response.status!=200 or body!=b'x'*config['http_response_bytes']:
                    raise ValueError('untimed HTTP probe payload changed')
            if peer.command('PING')!=b'PONG':raise ValueError('untimed Redis probe failed')
    except Exception as error:
        overall['probe_errors'].append(dict(type=type(error).__name__,detail=str(error)))
    finally:
        if measured and not notified:measured()
        for client in clients:
            try:client.close()
            except OSError:pass
        (out/'untimed-phase-probes.json.gz').write_bytes(gzip.compress(json.dumps(probes).encode()))
    rollback=event('rollback')
    if rollback is None:return results,overall,'guest stopped before restoration'
    overall['restoration_marker_at']=rollback['host_monotonic']
    after=phase('restored-image');overall.update(rollback_at=after['start'],end=after['end'])
    return results,overall,None


def host_workload(out, ports, applications, seconds, processes, stop, phase_events=None, started_callback=None,
                  measured_window=False,expect_live=False,measurement_finished=None,post_seconds=5,within_boot=False,switches=10,congestion=None,phase_started=None):
    congestion=congestion or {}
    readers=within_boot or bool(congestion)
    redis_keys=congestion.get('redis_key_count',1000)
    redis_bytes=congestion.get('redis_value_bytes',256)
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
        if readers:
            for worker_index in range(4):
                for offset in range(0,redis_keys,100):
                    values=[part for i in range(offset,min(offset+100,redis_keys))for part in(f'cs2:read:{worker_index}:{i}','r'*redis_bytes)]
                    master.command('MSET',*values)
        if congestion.get('fresh_phase_connections'):
            results,window,startup_error=fresh_congestion_workers(out,ports,seconds,stop,phase_events,
                started_callback,measurement_finished,congestion,phase_started)
        else:
            window = dict(measured_window=measured_window,continuous=measured_window,segmented=within_boot,events=phase_events,congestion=bool(congestion),**{k:congestion[k]for k in ('http_response_bytes','redis_value_bytes','redis_key_count')if k in congestion})
            def start_window():
                start = time.monotonic(); window.update(start=start, initial_start=start, end=start+seconds)
                if started_callback:
                    started_callback()
            barrier = threading.Barrier(17 if readers else 13, action=start_window)
            with ThreadPoolExecutor(max_workers=16 if readers else 12) as pool:
                futures = [pool.submit(worker,'http',side,ports[side],i,barrier,window,stop,out)
                           for side in ('selected','peer') for i in range(4)]
                futures += [pool.submit(worker,'redis','selected',ports['redis'],i,barrier,window,stop,out) for i in range(4)]
                if readers:futures += [pool.submit(worker,'redis-get','selected',ports['redis'],i,barrier,window,stop,out)for i in range(4)]
                startup_error = None
                try: barrier.wait(timeout=30)
                except threading.BrokenBarrierError as error:
                    startup_error = repr(error)
                    window.setdefault('start', time.monotonic())
                    window.setdefault('end', window['start'])
                if within_boot and startup_error is None:
                    while not stop.is_set()and not any(e['phase']=='upgrade_done'for e in phase_events):time.sleep(.01)
                    window.update(continuous=False,end=time.monotonic())
                elif measured_window and startup_error is None:
                    warm_started=window['start']
                    while not stop.is_set():
                        live=next((e for e in phase_events or [] if e['phase']=='live'),None)
                        if live or (not expect_live and time.monotonic()>=warm_started+5):break
                        time.sleep(.01)
                    if not stop.is_set():
                        begin=live['host_monotonic']if expect_live else time.monotonic()
                        window.update(start=begin,measured_start=begin,measured_end=begin+seconds)
                        while not stop.is_set() and time.monotonic()<begin+seconds:time.sleep(.01)
                        if congestion:
                            while not stop.is_set() and len(set(window.get('drained',{}))|set(window.get('finished_workers',{})))<16:time.sleep(.01)
                            window['measurement_drained_at']=time.monotonic()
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
        errors = [e for r in results for e in r['errors']]+window.get('probe_errors',[])
        passed = (not errors and not mismatches and not any(sync_delta.values()) and
                  replication_after.get('master_link_status') == 'up' and
                  replication_before.get('master_replid') == replication_after.get('master_replid') and
                  all(r['requests'] for r in results))
        timeline = {}
        for r in results:
            if window.get('fresh_phase_connections'):
                samples=json.loads(gzip.decompress((out/r['raw_latencies']).read_bytes()))
                for issued,done in samples:
                    second=int(done/1e9-window['start'])
                    timeline.setdefault((r['kind'],r['side'],second),[]).append(done-issued)
            else:
                for second,latencies in r['buckets'].items():
                    timeline.setdefault((r['kind'],r['side'],second),[]).extend(latencies)
        with (out/'timeline.csv').open('w') as stream:
            writer = csv.writer(stream); writer.writerow(('application','device','second','phase','completed','p50_ms','p99_ms','max_ms'))
            series=[('http','selected'),('http','peer'),('redis','selected')]+([('redis-get','selected')]if readers else[])
            for kind,side in series:
                last = max((key[2] for key in timeline if key[:2]==(kind,side)), default=-1)
                for second in range(max(math.ceil(seconds),last+1)):
                    values = sorted(timeline.get((kind,side,second),[]))
                    def phase_at(instant):
                        if window.get('fresh_phase_connections'):
                            spans=[('image',window.get('initial_start'),(window.get('initial_start')or 0)+seconds),
                                   ('upstream-nginx',window.get('measured_start'),window.get('measured_end')),
                                   ('restored-image',window.get('rollback_at'),window.get('end'))]
                            return next((name for name,start,end in spans if start is not None and end is not None and start<=instant<end),'drain')
                        seen = [e for e in (phase_events or []) if e['host_monotonic'] <= instant]
                        return seen[-1]['phase'] if seen else 'before'
                    begin, end = (phase_at(window['start']+second+offset) for offset in (0,1))
                    phase = begin if begin == end else 'transition'
                    writer.writerow((kind,side,second,phase if window.get('fresh_phase_connections')or second<seconds else 'drain',len(values),statistics.median(values)/1e6 if values else '',
                        values[max(0,math.ceil(.99*len(values))-1)]/1e6 if values else '',max(values)/1e6 if values else ''))
        segment_summary=within_boot_results(out,results,phase_events,switches,seconds/(switches+1))if within_boot else None
        for r in results:r.pop('buckets');r.pop('expected');r.pop('segment_samples',None)
        report = dict(baseline_only=True, upgrade_executed=False, passed=passed, seconds=seconds,
            ports=ports, connections=results, errors=errors, startup_error=startup_error,
            late_completions=sum(len(v) for key,v in timeline.items() if key[2]>=seconds), keys_checked=len(keys), mismatched_keys=mismatches,
            replication_sync_delta=sync_delta, replica_before=replication_before, replica_after=replication_after,
            http_continuity_failures=sum(bool(r['errors']) for r in results if r['kind']=='http'))
        if window.get('fresh_phase_connections'):
            report['late_completions_scope']='legacy completions after initial start+seconds, including later phases; phase window rows retain their own late completion counts'
        if measured_window:report['measurement_window']=window
        if within_boot:report['within_boot']=segment_summary
        if congestion:report['congestion_windows']=congestion_results(out,results,window,seconds)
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
  $bb cat /proc/$pid/cgroup >> /output/server-cgroups-$1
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
for knob in busy_poll busy_read; do
 [ ! -r /proc/sys/net/core/$knob ] || echo "$knob $($bb cat /proc/sys/net/core/$knob)" >> /output/busy-poll-defaults
done
$bb stty -F /dev/ttyS0 -echo
echo CS2_NETWORK_READY > /dev/console
while :; do
 read command < /dev/ttyS0
 set -- $command
 case "$1" in
 CS2_WORKLOAD_START) $bb touch /output/host-load-active ;;
 CS2_NETWORK_FINISH) $bb touch /output/host-finished ;;
 CS2_MEASUREMENT_DONE) $bb touch /output/measurement-done ;;
 CS2_PHASE_READY) /usr/bin/python3.12 /socket-state.py > /output/socket-state-$2.json; echo $? > /output/socket-state-$2.rc ;;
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
                       measured_window=False, captures=None,loader_diagnostic=False,load_verified_tiers=False,object_scope=False,retain_version=False):
    """Existing entry/scoped links with optional whole-version lifetime handoff."""
    captures=captures or dict(before='',live='',rollback='')
    child=captures['live']+'/bin/busybox touch /output/live-$1-$2; while [ ! -f /output/release-$1 ]; do sleep .05; done'
    retention=('/usr/bin/python3.12 /segment-control.py --library /libcomponent.so --bpftool /usr/local/bin/bpftool '
        '--retained-version tcp-bbr-port --retention-result /output/retained-version-$round-$rule.json --retained-command ')if retain_version else ''
    observation='''loader_pid=$!
   pids="$pids $loader_pid"
   $bb tail -n +1 -F /output/link-$round-$rule.log > /dev/console &
   tails="$tails $!"
   '''+loader_progress_script('kill -0 "$loader_pid" 2>/dev/null')+'''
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
    scope="--cgroup $group {'--objects' if object_scope else ''}"
   fi
   {captures['before']}
   {'/usr/local/bin/strace -qq -ttt -T -e trace=bpf,close -o /output/switch-syscalls-$round-$rule.log' if measured_window else ''} /image-link --result /output/tx-$round-$rule.json --jit-metadata {'--load-verified-tiers' if load_verified_tiers else ''} $scope "$plan" -- \
    {retention}$bb sh -c {shlex.quote(child)} sh "$round" "$rule" \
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
  {captures.get('measured','')}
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


def segmented_publication_script(a,captures=None):
    benchmark=bool(getattr(a,'libmicro_data_disk',None)or getattr(a,'udp_hash4',False))
    benchmark_start="""$bb sh -c 'echo 0 > /sys/fs/cgroup/libmicro/cgroup.procs; exec /usr/bin/python3.12 /segment-control.py --libmicro-loop' > /output/libmicro-loop.stdout 2>/output/libmicro-loop.stderr &
benchmark_pid=$!
while [ ! -e /output/segment-workloads-ready ] && kill -0 "$benchmark_pid" 2>/dev/null; do $bb sleep .01; done
"""if benchmark else''
    benchmark_stop="""$bb touch /output/segment-workloads-stop
wait "$benchmark_pid"
echo $? > /output/libmicro-loop.rc
"""if benchmark else''
    if getattr(a,'udp_hash4',False):
        benchmark_start=benchmark_start.replace('libmicro','udp-hash4')
        benchmark_stop=benchmark_stop.replace('libmicro','udp-hash4')
    control=('/usr/bin/python3.12 /segment-control.py --entry-segments --library /libcomponent.so --marker /dev/console '
        '--segment-seconds '+str(a.segment_seconds)+' --switches '+str(a.within_boot_switches)+
        (' --ready-file /output/segment-ready --go-file /output/segment-workloads-ready'if a.build_data_disk or getattr(a,'postgres_data_disk',None) or getattr(a,'libmicro_data_disk',None) or getattr(a,'udp_hash4',False) else''))
    if getattr(a,'global_then_cgroup',False):control+=' --global-then-cgroup'
    if getattr(a,'selection_cgroup',None):
        control+=' --selection-cgroup '+shlex.quote(a.selection_cgroup)+' --bootstrap-receipt /output/tx-1-1.json --bootstrap-plan /switch/image.tsv'
    if getattr(a,'retain_stored_addresses',False):
        control+=' --retain-stored-addresses --retained-version '+shlex.quote(a.retained_version)
        if getattr(a,'stored_site_inventory',None):
            control+=' --stored-site-inventory /stored-sites.csv --stored-image-plan /switch/image.tsv'
    if getattr(a,'callback_witness',False):control+=' --callback-witness'
    if getattr(a,'image_only_segments',False):control+=' --image-only-segments'
    if getattr(a,'switch_markers',False):control+=' --switch-markers'
    if (getattr(a,'record_update_memory',False) or getattr(a,'retain_stored_addresses',False)):control+=' --record-update-memory'
    child=('$bb sh -c '+shlex.quote(captures['live']+'\nexec '+control)+' sh 1 1')if captures else control
    command=child if getattr(a,'image_only_segments',False)else('/image-link --result /output/tx-1-1.json --jit-metadata '+
        ('--load-verified-tiers 'if getattr(a,'load_verified_tiers',False)else'')+
        ('--cgroup '+shlex.quote(a.selection_cgroup)+' 'if getattr(a,'selection_cgroup',None)and not getattr(a,'global_then_cgroup',False)else'')+
        '/switch/image.tsv -- '+child)
    if getattr(a,'update_stream',None):
        command='/bin/busybox setsid '+control.replace('--entry-segments','--update-stream /update-stream.json')
    return '''(
while [ ! -f /output/host-load-active ] && [ ! -f /output/host-finished ]; do $bb sleep .05; done
round=1; rule=1
'''+(segment_database(a)[1].replace('-T330 ','-T2147483647 ')+''' &
segment_pg_pid=$!
$bb touch /output/segment-workloads-ready
'''if getattr(a,'postgres_data_disk',None)else'')+('echo CS2_SWITCH bootstrap_begin 0 upstream > /dev/console\n'if getattr(a,'switch_markers',False)else'')+('('+captures['before']+') || :\n'if captures else'')+('''$bb cat /proc/meminfo > /output/segment-meminfo-before-load
'''if (getattr(a,'record_update_memory',False) or getattr(a,'retain_stored_addresses',False))else'')+'''
'''+benchmark_start+command+''' > /output/link-1-1.log 2>&1 &
loader_pid=$!
'''+loader_progress_script('kill -0 "$loader_pid" 2>/dev/null')+'''
monitor_pid=$!
$bb tail -n +1 -F /output/link-1-1.log > /dev/console &
tail_pid=$!
set +e
'''+('''while [ ! -e /output/segment-ready ] && kill -0 "$loader_pid" 2>/dev/null; do $bb sleep .05; done
'''+segment_database(a)[1].replace('-T330 ','-T'+str(int(a.seconds*2+30))+' ')+''' &
segment_pg_pid=$!
/usr/bin/python3.12 /segment-control.py --build-loop > /output/segment-build-loop.stdout 2>/output/segment-build-loop.stderr &
segment_build_pid=$!
$bb touch /output/segment-workloads-ready
'''if a.build_data_disk else'')+'''
wait "$loader_pid"
loader_rc=$?
echo "$loader_rc" > /output/segment-loader.rc
'''+('''if [ "$loader_rc" -ne 0 ]; then
 $bb kill -KILL "-$loader_pid" 2>/dev/null || :
fi
'''if getattr(a,'update_stream',None)else'')+'''
'''+('''$bb cat /proc/meminfo > /output/segment-meminfo-after-loader
'''if (getattr(a,'record_update_memory',False) or getattr(a,'retain_stored_addresses',False))else'')+'''
kill "$monitor_pid" "$tail_pid" 2>/dev/null
'''+('''# The original image-link and segment controller have both exited.
if [ -e /output/callback-witness/ready.json ]; then
 echo "CS2_CALLBACK_POST_LOADER $(/bin/busybox cat /proc/uptime)" > /dev/console
 $bb touch /output/callback-witness/go
 while [ ! -e /output/callback-witness/done.json ]; do
  callback_pid=$(/usr/bin/python3.12 -c 'import json; print(json.load(open("/output/callback-witness/ready.json"))["pid"])')
  kill -0 "$callback_pid" 2>/dev/null || break
  $bb sleep .05
 done
fi
'''if getattr(a,'callback_witness',False)else'')+('$bb touch /output/segment-workloads-stop\n'if a.build_data_disk else'')+(captures['rollback']if captures else'')+(''''''+('wait "$segment_build_pid"\necho $? > /output/segment-build-loop.rc\n'if a.build_data_disk else'')+('kill -ALRM "$segment_pg_pid"\n'if getattr(a,'postgres_data_disk',None)else'kill -INT "$segment_pg_pid"\n')+'''wait "$segment_pg_pid"
echo $? > /output/segment-pgbench.rc
pg_amcheck --install-missing --heapallindexed --parent-check --jobs=4 -h /data/pg/socket -U postgres postgres > /output/segment-pg-check.txt 2>/output/segment-pg-check.stderr
echo $? > /output/segment-pg-check.rc
su -s /bin/sh -c 'pg_ctl -D /data/pg/data -m fast -w stop' postgres > /output/segment-pg-stop.txt 2>&1
'''if a.build_data_disk or getattr(a,'postgres_data_disk',None) else'')+'''
'''+benchmark_stop+'''
snapshot rollback-1
$bb touch /output/upgrade-done
$bb printf '\nCS2_UPGRADE_DONE\n' > /dev/console
) &
upgrade_pid=$!
'''


def segment_database(a):
    from tools.eval.workloads.applications import application_launch
    database=application_launch(('database',),'postgres',5,330,1000000)[len(SETUP):].replace('/tmp/pgbench','/output/segment-pgbench')
    clients=getattr(a,'postgres_clients',16);threads=getattr(a,'postgres_threads',4)
    database=database.replace('-c16 -j4 ',f'-c{clients} -j{threads} ')
    if getattr(a,'postgres_workload','tpcb-like')=='simple-update':
        database=database.replace('pgbench --random-seed','pgbench -N --random-seed')
    if clients>100:
        database=database.replace('-c shared_buffers=128MB',f'-c shared_buffers=128MB -c max_connections={clients+32}')
    if getattr(a,'selection_cgroup',None):
        prefix=('$bb sh -c '+shlex.quote('echo 0 > "$1/cgroup.procs"; shift; exec "$@"')+
                ' sh '+shlex.quote(a.selection_cgroup)+' ')
        database=database.replace("su -s /bin/sh -c 'pg_ctl",prefix+"su -s /bin/sh -c 'pg_ctl",1)
    timed=next(line for line in database.splitlines()if line.startswith('pgbench ')and'/output/database.txt'in line)
    before=database.split(timed,1)[0]
    return before.replace('/tmp/pg','/data/pg'),timed.replace('/tmp/pg','/data/pg')


def segment_libmicro_setup(a):
    if getattr(a,'udp_hash4',False):
        return '$bb mkdir -p /sys/fs/cgroup\n$bb mount -t cgroup2 none /sys/fs/cgroup\n$bb mkdir -p /sys/fs/cgroup/udp-hash4\n'
    device='/dev/vdb'if a.workload_disk else'/dev/vda'
    return ('$bb mkdir -p /sys/fs/cgroup\n$bb mount -t cgroup2 none /sys/fs/cgroup\n'
            '$bb mkdir -p /sys/fs/cgroup/libmicro /data\n$bb mount -t ext4 '+device+' /data\n'
            '$bb dd if=/dev/zero of=/data/libmicro-vfile bs=1048576 count=10 > /output/libmicro-dd.stdout 2>/output/libmicro-dd.stderr\n')


def segment_postgres_setup(a):
    # Reuse the canonical data input through the existing QEMU snapshot path.
    device='/dev/vdb'if a.workload_disk else'/dev/vda'
    scope=''
    if getattr(a,'selection_cgroup',None):
        scope=('$bb mkdir -p /sys/fs/cgroup\n$bb mount -t cgroup2 none /sys/fs/cgroup\n'+
               '$bb mkdir -p '+shlex.quote(a.selection_cgroup)+'\n')
    observation=''
    if getattr(a,'selection_cgroup',None):
        observation=('$bb cat /data/pg/data/postmaster.pid > /output/database-postmaster.pid\n'+
                     '$bb cat /proc/$($bb head -n1 /data/pg/data/postmaster.pid)/cgroup > /output/database-cgroup\n'+
                     '$bb cat /proc/cpuinfo > /output/guest-cpuinfo\n')
    return scope+'$bb mkdir -p /data\n$bb mount -t ext4 '+device+' /data\n'+segment_database(a)[0]+observation


def segment_build_setup(a):
    from tools.eval.workloads.compilation import DISK_SETUP
    setup=DISK_SETUP.replace('/dev/vda','/dev/vdb').replace(' -o ro /dev/vdb',' /dev/vdb')
    # The sustained task must write the already-attached ext4 data filesystem.
    # QEMU snapshot=on preserves its installed userland input. A ramfs overlay
    # kept all database/WAL and repeated build writes unevictable in 2425.
    setup=setup.replace('$bb mount -t overlay overlay -o lowerdir=/data,upperdir=/tmp/compile-upper,workdir=/tmp/compile-work /guestroot',
                        '$bb mount --bind /data /guestroot')
    return setup+segment_database(a)[0]


def configured_launch(a):
    script=launch()
    if getattr(a,'congestion_config',None):
        config=json.loads(a.congestion_config.read_text())
        script=script.replace('bs=4096 count=1',f'bs={config["nginx_response_bytes"]} count=1',1)
        startup='nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf\n'
        scoped='$bb mkdir -p /sys/fs/cgroup\n$bb mount -t cgroup2 none /sys/fs/cgroup\n$bb mkdir -p /sys/fs/cgroup/nginx-selected\n'
        scoped+='$bb sh -c \'echo 0 > /sys/fs/cgroup/nginx-selected/cgroup.procs; exec nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf\'\n'
        script=script.replace(startup,scoped,1)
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
    if getattr(a,'update_stream',None) and not a.scope_pair:
        script=script.replace('echo CS2_NETWORK_READY > /dev/console',
            '$bb mkdir -p /sys/fs/cgroup\n$bb mount -t cgroup2 none /sys/fs/cgroup\n'
            'echo CS2_NETWORK_READY > /dev/console',1)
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
    if getattr(a,'m10_pair',None):
        from importlib import import_module
        m10=import_module('tools.eval.composition.scoped')
        script=script.replace('echo CS2_NETWORK_READY > /dev/console',m10.network_launch(a)+'echo CS2_NETWORK_READY > /dev/console')
        script=script.replace('snapshot after\n','wait "$upgrade_pid"\nsnapshot after\n')
        script=script.replace(' CS2_WORKLOAD_START)',
            ' COMPOSE_WITNESS_GO) $bb touch /output/m10-go-$2-$3 ;;\n COMPOSE_WITNESS_RELEASE) $bb touch /output/m10-release-$2-$3 ;;\n COMPOSE_WITNESS_CLOSED) $bb touch /output/m10-closed ;;\n COMPOSE_RETIRED_GO) $bb touch /output/m10-retired-go-$2 ;;\n COMPOSE_RETIRED_RELEASE) $bb touch /output/m10-retired-release-$2 ;;\n CS2_WORKLOAD_START)')
        return observed_launch(script,compress_counts=bool(getattr(a,'update_stream',None)))
    if a.package:
        captures=None
        if getattr(a,'capture_loader',False):
            from tools.eval.workloads.applications import loader_capture_command
            callback_offsets=None
            if getattr(a,'callback_witness',False):
                from tools.aot.tasks import struct_members
                offsets=struct_members(a.tree/'inputs'/(a.image+'.vmlinux'),
                    dict(ext4_inode_info=['vfs_inode','i_rsv_conversion_work'],work_struct=['func'],
                         inode=['i_ino','i_sb'],super_block=['s_dev']))
                work=offsets['ext4_inode_info.i_rsv_conversion_work']-offsets['ext4_inode_info.vfs_inode']
                callback_offsets=dict(work=work,function=work+offsets['work_struct.func'],
                    inode_number=offsets['inode.i_ino']-work,
                    inode_superblock=offsets['inode.i_sb']-work,
                    superblock_device=offsets['super_block.s_dev'])
                journal_workers={'retained_entry_release_work':'release_work',
                                 'retained_entry_retire_work':'retire_work'}
                requested=set(getattr(a,'capture_work_function',())) & journal_workers.keys()
                if requested:
                    try:
                        fields=['count','code_count','active','published','programs','code_programs']
                        journal=struct_members(a.tree/'inputs'/(a.image+'.vmlinux'),
                            dict(entry_set=['release_work','retire_work',*fields],delayed_work=['work']))
                        callback_offsets['worker_journals']={name:dict(
                            work_offset=journal['entry_set.'+journal_workers[name]]+journal['delayed_work.work'],
                            fields={field:journal['entry_set.'+field]for field in fields})
                            for name in sorted(requested)}
                    except (OSError,ValueError,KeyError) as error:
                        callback_offsets['worker_journal_error']=str(error)
            captures={moment:loader_capture_command(a.package.parent.name,a.image,a.run,moment,
                '/output/tx-'+('$1-$2' if moment=='live' else '$round-$rule')+'.json',
                '$1-$2' if moment=='live' else '$round-$rule',
                jit_programs=getattr(a,'capture_jit_program',()),
                work_functions=getattr(a,'capture_work_function',()),
                release_trace_offset=getattr(a,'capture_release_trace_offset',None),callback_offsets=callback_offsets)
                for moment in ('before','live','rollback')}
        if getattr(a,'congestion_config',None)and config.get('fresh_phase_connections'):
            captures=captures or dict(before='',live='',rollback='')
            captures['measured']='/usr/bin/python3.12 /socket-state.py > /output/socket-state-live.json; echo $? > /output/socket-state-live.rc'
        if getattr(a,'within_boot_switches',0):
            setup=segment_libmicro_setup(a)if getattr(a,'libmicro_data_disk',None)or getattr(a,'udp_hash4',False)else segment_postgres_setup(a)if getattr(a,'postgres_data_disk',None)else segment_build_setup(a)if a.build_data_disk else''
            publication=segmented_publication_script(a,captures)
        else:
            setup='';publication=publication_script(a.switch_rounds,a.rules,0 if getattr(a,'congestion_config',None) else a.switch_hold,a.switch_wait,((a.scope_pair or bool(getattr(a,'congestion_config',None))) and not(getattr(a,'congestion_config',None)and config.get('publication_scope')=='global')),bool(a.peer_package),a.witness,a.witness_function,a.publication_diagnostic,a.measured_window,captures,getattr(a,'loader_diagnostic',False),getattr(a,'load_verified_tiers',False),bool(getattr(a,'congestion_config',None)) and config.get('object_scope',True),getattr(a,'retain_stored_addresses',False))
        script=script.replace('echo CS2_NETWORK_READY > /dev/console',
            setup+'echo CS2_NETWORK_READY > /dev/console\n'+publication)
        script=script.replace('snapshot after\n','wait "$upgrade_pid"\nsnapshot after\n')
    else:
        diagnostic=''
        if getattr(a,'capture_loader',False):
            from tools.eval.workloads.applications import loader_capture_command
            diagnostic=loader_capture_command('baseline',a.image,a.run,'live',None,
                release_trace_offset=getattr(a,'capture_release_trace_offset',None))
            script=script.replace('snapshot after\n',loader_capture_command(
                'baseline',a.image,a.run,'rollback',None)+'snapshot after\n')
        script=script.replace('echo CS2_NETWORK_READY > /dev/console',
                              diagnostic+'$bb touch /output/upgrade-done\necho CS2_NETWORK_READY > /dev/console')
    if getattr(a,'libmicro_data_disk',None):
        from tools.aot.tasks import btf_types
        page_bytes=next(size for _,name,kind,size,_ in btf_types(a.tree/'inputs'/(a.image+'.vmlinux'))if kind==4 and name=='page')
        script=script.replace('--libmicro-loop','--libmicro-loop --folio-page-bytes '+str(page_bytes))
    return observed_launch(script,compress_counts=bool(getattr(a,'update_stream',None)))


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


def delay_calibration(a):
    """Observe guest RTT while changing QEMU's native buffer interval."""
    from tools.kvm_guest.memory import QMP
    script=r'''
bb=/bin/busybox
$bb stty -F /dev/ttyS0 -echo
$bb ip link set eth0 up
$bb ip addr add 10.71.0.15/24 dev eth0
for interval in 5000 10000 20000; do
 echo "TCP_DELAY_SET $interval" > /dev/console
 while read -r reply; do [ "$reply" = "TCP_DELAY_GO $interval" ] && break; done < /dev/ttyS0
 if $bb ping -c 20 -i .05 -W 2 10.71.0.2 > /output/ping-$interval 2>&1; then echo 0; else echo $?; fi > /output/ping-$interval.rc
done
'''
    subprocess.run(['/bin/busybox','sh','-n'],input=script,text=True,check=True)
    if a.dry_run:
        print(json.dumps(dict(guest=False,cpus=a.guest_vcpus,intervals_us=[5000,10000,20000],launch=script)));return
    out=a.tree/'raw/driver-upgrade'/a.run
    out.mkdir(parents=True,exist_ok=False)
    (out/'launch.sh').write_text(script)
    subprocess.run(['taskset','-cp',a.cpus,str(os.getpid())],check=True,stdout=subprocess.DEVNULL)
    settings=[]
    with tempfile.TemporaryDirectory(prefix='tcp-delay-',dir='/var/tmp')as temporary:
        qmp_path=Path(temporary)/'qmp.sock'
        seen=bytearray()
        def callback(process,data):
            # Shared guest transport delivers chunks, not complete lines.
            seen.extend(data)
            for match in re.finditer(rb'TCP_DELAY_SET (\d+)\r?\n',seen):
                interval=int(match[1])
                if any(row['requested_us']==interval for row in settings):continue
                qmp=QMP(qmp_path)
                try:
                    qmp.command('qom-set',dict(path='/objects/fb0',property='interval',value=interval))
                    actual=qmp.command('qom-get',dict(path='/objects/fb0',property='interval'))
                    settings.append(dict(requested_us=interval,actual_us=actual,host_monotonic=time.monotonic()))
                    (out/'settings.json').write_text(json.dumps(settings,indent=2)+'\n')
                finally:qmp.close()
                process.stdin.write(f'TCP_DELAY_GO {interval}\n'.encode());process.stdin.flush()
        options=['-netdev','user,id=selected,net=10.71.0.0/24',
                 '-device','virtio-net-pci,netdev=selected,mac=52:54:00:71:00:01',
                 '-object','filter-buffer,id=fb0,netdev=selected,queue=all,interval=5000',
                 '-qmp',f'unix:{qmp_path},server=on,wait=off']
        guest(out/'staging',out,a.tree/'inputs'/(a.image+'.bzImage'),{},script,'guest',
              memory_mib=a.memory_mib,cpus=a.guest_vcpus,timeout_seconds=180,
              extra_qemu_args=options,on_serial=callback,retire_staging=True)
    rows=[]
    for interval in (5000,10000,20000):
        text=gzip.decompress((out/f'guest/ping-{interval}.gz').read_bytes()).decode()
        status=int(gzip.decompress((out/f'guest/ping-{interval}.rc.gz').read_bytes()))
        samples=sorted(float(v)for v in re.findall(r'time[=<]([0-9.]+) ms',text))
        packet=re.search(r'(\d+) packets transmitted, (\d+) packets received',text)
        rows.append(dict(interval_us=interval,returncode=status,transmitted=int(packet[1])if packet else None,
            received=int(packet[2])if packet else None,samples=len(samples),
            mean_ms=statistics.mean(samples)if samples else None,min_ms=min(samples)if samples else None,
            max_ms=max(samples)if samples else None,p99_ms=samples[max(0,math.ceil(.99*len(samples))-1)]if samples else None))
    with (out/'calibration.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(raw=str(out),rows=rows)))


def network_report(a,out,host_report,phase_events):
    """Publish retained outcomes before returning a workload failure."""
    if gzip.decompress((out/'guest/complete.gz').read_bytes()).strip()!=b'baseline-complete': raise ValueError('guest incomplete')
    if a.within_boot_switches and (a.build_data_disk or a.postgres_data_disk):within_boot_guest_results(out,phase_events,include_build=bool(a.build_data_disk))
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
    if a.update_stream:
        stream_result=out/'guest/segment-controller.json.gz'
        if stream_result.exists():
            executed=any(r.get('applied') for r in json.loads(gzip.decompress(stream_result.read_bytes())).get('steps',[]))
    experimental=bool(a.package)and not a.image_only_segments
    result=dict(baseline_only=not experimental,upgrade_requested=experimental,
                input_package_staged=bool(a.package),image_only_control=a.image_only_segments,
                upgrade_executed=bool(executed),transactions=transactions,phase_events=phase_events,
                phase_scope='host-received serial notifications; transition bins retained; not exact guest switch instants',
                rule_count_requested=a.rules if experimental else 0,
                untimed_body_observer=a.witness,
                passed=bool(host_report.get('passed')) and not (out/'host-error.json').exists(),raw=str(out),devices=devices,
                host_affinity=None if getattr(a,'report_only',False) else sorted(os.sched_getaffinity(0)),
                host_affinity_requested=a.cpus,affinity_contract='shared pool inherited by QEMU, replica and host workers; retained-only report leaves unrecorded affinity unknown')
    if a.m10_pair:
        from importlib import import_module
        pair=json.loads(a.m10_pair.read_text())
        m10=import_module('tools.eval.composition.scoped')
        result['m10']=m10.analyze(out,a.m10_rounds,pair,pair['components'],False)
        status=out/'guest/m10-controller.rc.gz'
        result['m10_controller_returncode']=int(gzip.decompress(status.read_bytes()))if status.exists()else None
        result['passed']=result['passed']and result['m10_controller_returncode']==0 and all(str(row['loader_rc'])=='0' for row in result['m10']['phases'])
    if a.libmicro_data_disk:result['libmicro']=within_boot_libmicro_results(out,phase_events)
    if a.udp_hash4:result['udp_hash4']=within_boot_libmicro_results(out,phase_events,'udp-hash4')
    if a.within_boot_switches:
        result['within_boot']=json.loads((out/'within-boot-summary.json').read_text())
        result['controller']=json.loads(gzip.decompress((out/'guest/segment-controller.json.gz').read_bytes()))if(out/'guest/segment-controller.json.gz').exists()else None
        result['workload_status']={name:(gzip.decompress((out/'guest'/(name+'.gz')).read_bytes()).decode().strip()
            if(out/'guest'/(name+'.gz')).exists()else None)for name in ['segment-loader.rc','segment-build-loop.rc','segment-pgbench.rc','segment-pg-check.rc','libmicro-loop.rc','udp-hash4-loop.rc']}
        statuses=[int(result['workload_status'][name])for name in ['segment-loader.rc','segment-build-loop.rc','segment-pg-check.rc','libmicro-loop.rc','udp-hash4-loop.rc']if result['workload_status'][name]is not None]
        result['controller_returncode']=next((rc for rc in statuses if rc),0)
        result['passed']=result['passed']and result['controller_returncode']==0
    if a.measured_window:
        (out/'result.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()))
        print(json.dumps({key:result[key]for key in ('passed','baseline_only','upgrade_executed','raw')}))
    else:
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result))
    if not result['passed']:raise SystemExit(1)
    if a.within_boot_switches:raise SystemExit(result['controller_returncode'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree',type=Path,required=True)
    parser.add_argument('--applications',type=Path,required=True)
    parser.add_argument('--prepare-libmicro',action='store_true')
    parser.add_argument('--prepare-udp-hash4',action='store_true')
    parser.add_argument('--prepare-neper',action='store_true',help='prepare the official tcp_stream benchmark in the canonical app base')
    parser.add_argument('--run',required=True)
    parser.add_argument('--image',choices=('native','aot'),required=True)
    parser.add_argument('--seconds',type=int,default=30)
    parser.add_argument('--cpus',default='0-3')
    parser.add_argument('--guest-vcpus',type=int,default=4,help='vCPUs within the frozen kernel NR_CPUS limit')
    parser.add_argument('--global-then-cgroup',action='store_true',help='same loaded graph: image/global/cgroup in one boot')
    parser.add_argument('--selection-cgroup',help='scope the segmented component and PostgreSQL postmaster to this guest cgroup')
    parser.add_argument('--postgres-clients',type=int,default=16)
    parser.add_argument('--postgres-threads',type=int,default=4)
    parser.add_argument('--postgres-workload',choices=('tpcb-like','simple-update'),default='tpcb-like')
    parser.add_argument('--cpu',help='QEMU CPU model for fidelity controls; shared guest default when omitted')
    parser.add_argument('--package', type=Path, help='prepared whole-component candidate; no compilation')
    parser.add_argument('--peer-package', type=Path, help='second composition on the peer HTTP server')
    parser.add_argument('--workload-disk', type=Path, help='existing ext4 workload data, QEMU snapshot writes only')
    parser.add_argument('--scope-pair', action='store_true')
    parser.add_argument('--delay-calibration',action='store_true',help='guest ping RTT at QEMU buffer intervals5/10/20ms')
    parser.add_argument('--filter-buffer-us',type=int,default=0,help='QEMU guest NIC periodic buffering;0 leaves it absent')
    parser.add_argument('--report-only',action='store_true',help='report retained network run without a guest')
    parser.add_argument('--congestion-config',type=Path,help='whole TCP component socket scope and bulk payloads')
    parser.add_argument('--capture-loader',action='store_true',help='read exposed binding/rule/provider/reference interfaces before/live/after rollback')
    parser.add_argument('--load-verified-tiers',action='store_true',help='explicit item24 arm: stock-verifier loads for manifest verified entries; receipt records actual execution tiers')
    parser.add_argument('--capture-jit-program',action='append',default=[],help='diagnostic JIT/function inventories mirrored to serial for these program names')
    parser.add_argument('--capture-work-function',action='append',default=[],help='observe these exported JIT functions with stock workqueue events')
    parser.add_argument('--capture-journal-body',action='store_true',help='untimed first private release-worker entry: read its BTF journal and declared program reference arrays')
    parser.add_argument('--capture-release-trace-offset',type=int,help='diagnostic release kprobes using the retained BTF byte offset of bpf_prog.bpf_func')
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
    parser.add_argument('--bootstrap-package',type=Path,help='retain a globally published release repair through this regression')
    parser.add_argument('--map-create-package',type=Path,
        help='hold the retained approved one-line map_create version during this arm')
    parser.add_argument('--memory-mib', type=int, default=2048)
    parser.add_argument('--measured-window',action='store_true',help='keep traffic across cold load and rollback; measure thirty seconds after live')
    parser.add_argument('--pairs',type=int,default=0,help='alternating original-image/upstream windows per image')
    parser.add_argument('--retire-completed',action='store_true',help='retire successful arm launch caches; preserve all captured outputs')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--switch-markers',action='store_true',help='log transition brackets for per-request application response-gap analysis')
    parser.add_argument('--within-boot-switches',type=int,default=0,help='one prepared global graph, alternating image/upstream segments')
    parser.add_argument('--update-stream',type=Path,help='retained ordered version manifest; one boot, one final rollback')
    parser.add_argument('--image-only-segments',action='store_true',help='same segmented workload with package bytes staged but no experimental component load/publication')
    parser.add_argument('--retain-stored-addresses',action='store_true',help='experiment-side program FD holder survives rollback until guest shutdown')
    parser.add_argument('--record-update-memory',action='store_true',help='retain guest meminfo before load and before/after every segmented policy update')
    parser.add_argument('--callback-witness',action='store_true',help='keep upstream-created inodes and write after the original loader exits; separate untimed diagnostic')
    parser.add_argument('--retained-version',default='ext4/upstream-native-2470')
    parser.add_argument('--stored-site-inventory',type=Path,
        help='stored-address site CSV; the holder keeps only the programs whose object carries a site')
    parser.add_argument('--stored-image-plan',type=Path,
        help='plan the sites were reviewed against; defaults to the staged package image.tsv')
    parser.add_argument('--segment-seconds',type=float,default=30)
    parser.add_argument('--udp-hash4',action='store_true',help='repeat published UDP reconnect lookup benchmark')
    parser.add_argument('--libmicro-data-disk',type=Path,help='existing ext4 input for official cached pwrite workload')
    parser.add_argument('--postgres-data-disk',type=Path,help='existing ext4 data input for continuous pgbench without a compiler workload')
    parser.add_argument('--build-data-disk',type=Path,help='keep the existing libbpf/Pg workload beside segmented ext4 HTTP/Redis')
    parser.add_argument('--m10-pair',type=Path,help='existing four-family M10 pair under continuous clients')
    parser.add_argument('--m10-data-disk',type=Path,help='existing ext4 input, QEMU snapshot writes')
    parser.add_argument('--m10-rounds',type=int,default=13)
    a=parser.parse_args()
    if a.global_then_cgroup:a.within_boot_switches=2
    if a.delay_calibration:return delay_calibration(a)
    if a.report_only:
        out=a.tree/'raw/driver-upgrade'/a.run
        report=json.loads((out/'host-results.json').read_text())
        return network_report(a,out,report,report.get('measurement_window',{}).get('events',[]))
    congestion=json.loads(a.congestion_config.read_text())if a.congestion_config else None
    if a.prepare_udp_hash4:return prepare_udp_hash4(a.applications,a.dry_run)
    if a.prepare_libmicro:return prepare_libmicro(a.applications,a.dry_run)
    if a.prepare_neper:return prepare_neper(a.applications,a.dry_run)
    if a.update_stream:
        a.within_boot_switches=len(json.loads(a.update_stream.read_text())['records'])+1
    if a.within_boot_switches:
        a.measured_window=True;a.seconds=(a.within_boot_switches+1)*a.segment_seconds
    if a.m10_pair:
        a.witness=True;a.within_boot_switches=a.m10_rounds*8;a.measured_window=True;a.seconds=max(1800,a.m10_rounds*300)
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
    if congestion and congestion.get('fresh_phase_connections'):
        socket_state=out/'socket-state.py';socket_state.write_text(SOCKET_STATE)
        files['socket-state.py']=socket_state
    if a.udp_hash4:files['usr/local/bin/udp-hash4-bench']=a.applications/'udp-hash4-bench'
    if a.libmicro_data_disk:files['usr/local/bin/libmicro-pwrite']=a.applications/'libmicro-pwrite'
    if a.within_boot_switches or a.retain_stored_addresses:
        from tools.toolchain import HOME
        from tools.eval.workloads.applications import runtime_dependencies
        files.update({'segment-control.py':ROOT/'tools/eval/composition/controller.py',
                      'libcomponent.so':HOME/'llvm-bpf/bin/libcomponent.so',
                      'usr/local/bin/bpftool':a.tree/'build/tools/bpf/bpftool/bpftool'})
        files.update(runtime_dependencies({k:v for k,v in files.items()if k.endswith('.so')or k.endswith('/bpftool')},()))
        if a.build_data_disk or a.postgres_data_disk:
            from tools.eval.workloads.compilation import stage_files
            from tools.eval.workloads.applications import application_files
            if a.build_data_disk:files.update(stage_files())
            files.update(application_files(a.applications,('database',),'postgres',postgres_tools=('pg_amcheck',)))
    if a.update_stream:
        files['update-stream.json']=a.update_stream
        for index,row in enumerate(json.loads(a.update_stream.read_text())['records']):
            if row.get('package'):
                files.update({'stream/'+str(index)+'/'+name:Path(source) for name,source in
                    json.loads((Path(row['package'])/'files.json').read_text()).items()})
    if a.measured_window and a.package:
        from tools.eval.workloads.applications import runtime_dependencies
        tracing={'usr/local/bin/strace':Path(shutil.which('strace'))}
        files.update(tracing);files.update(runtime_dependencies(tracing,()))
    if a.m10_pair:
        from importlib import import_module
        import_module('tools.eval.composition.scoped').network_files(a,out,files)
    script=configured_launch(a)
    if a.package:
        from tools.toolchain import HOME
        files['image-link']=HOME/'llvm-bpf/bin/image-link'
        for prefix,package in (('switch',a.package),('peer-switch',a.peer_package)):
            if package:
                files.update({prefix+'/'+name:Path(source) for name,source in json.loads((package/'files.json').read_text()).items()})
    if a.stored_site_inventory:
        files['stored-sites.csv']=a.stored_site_inventory
        if a.stored_image_plan:
            files['switch/image.tsv']=a.stored_image_plan
    if getattr(a,'capture_loader',False):
        from tools.eval.workloads.applications import loader_capture_files
        files.update(loader_capture_files(a.tree,a.package,out,
            '/sys/fs/cgroup/nginx-selected' if a.scope_pair else 'global'))
    if a.map_create_package:
        from importlib import import_module
        case=import_module('tools.eval.workloads.application_cases')
        script=case.with_map_create_version(a,out,files,script)
    if a.bootstrap_package:
        from types import SimpleNamespace
        from importlib import import_module
        case=import_module('tools.eval.workloads.application_cases')
        script=case.with_map_create_version(SimpleNamespace(map_create_package=a.bootstrap_package),
                                           out,files,script,name='bootstrap',keep_published=True)
    (out/'launch.sh').write_text(script)
    subprocess.run(['/bin/busybox','sh','-n'],input=script,text=True,check=True)
    record_inputs(a.tree,out,a.guest_vcpus,extra=[Path(__file__),out/'launch.sh',*files.values(),
        *([ROOT/'tools/eval/composition/journal_memory.py']if getattr(a,'capture_journal_body',False)else[])])
    ports={}
    for name in ['selected','peer','redis','replica']:
        port=free_port()
        while port in ports.values(): port=free_port()
        ports[name]=port
    options=['-cpu',a.cpu] if a.cpu else []
    diagnostic_directory=tempfile.TemporaryDirectory(prefix='nic-publication-',dir='/var/tmp') if a.publication_diagnostic else None
    diagnostic_worker=None;diagnostic_rips=[];diagnostic_records=[];diagnostic_errors={}
    segment_directory=tempfile.TemporaryDirectory(prefix='nic-segments-',dir='/var/tmp')if a.within_boot_switches else None
    if segment_directory:
        qmp=Path(segment_directory.name)/'qmp.sock';options+=['-qmp',f'unix:{qmp},server=on,wait=off']
    elif diagnostic_directory:
        qmp=Path(diagnostic_directory.name)/'qmp.sock'
        options+=['-qmp',f'unix:{qmp},server=on,wait=off']
    if a.m10_data_disk:
        options+=['-drive',f'if=virtio,format=raw,file={a.m10_data_disk},snapshot=on']
    if a.workload_disk:
        options+=['-drive',f'if=virtio,format=raw,file={a.workload_disk},snapshot=on']
    if a.build_data_disk or a.postgres_data_disk or a.libmicro_data_disk:
        from tools.eval.workloads.compilation import disk_args
        options+=[option.replace('readonly=on','snapshot=on')if a.within_boot_switches else option
                  for option in disk_args(a.libmicro_data_disk or a.postgres_data_disk or a.build_data_disk)]
    for side,network,mac in [('selected',71,'52:54:00:71:00:01'),('peer',72,'52:54:00:72:00:01')]:
        forward=f'hostfwd=tcp:127.0.0.1:{ports[side]}-10.{network}.0.15:8080'
        if side=='selected': forward+=f',hostfwd=tcp:127.0.0.1:{ports["redis"]}-10.71.0.15:6379'
        options+=['-netdev',f'user,id={side},net=10.{network}.0.0/24,{forward}',
                  '-device',f'virtio-net-pci,netdev={side},mac={mac}']
        if a.filter_buffer_us:
            options+=['-object',f'filter-buffer,id=buffer-{side},netdev={side},queue=all,interval={a.filter_buffer_us}']
    observer_jit=None
    journal_armed=False
    m10_scopes={}
    witness_directory=tempfile.TemporaryDirectory(prefix='nic-body-',dir='/var/tmp') if a.witness else None
    if a.witness:
        from tools.kvm_guest.observation import JitObservation
        from tools.aot.tasks import struct_members
        from importlib import import_module
        current_task_offset=import_module('tools.eval.composition.scoped').current_task_offset
        observer_jit=JitObservation(str(Path(witness_directory.name)/'gdb.sock'),out)
        offsets=struct_members(a.tree/'inputs/native.vmlinux',dict(task_struct=['comm','pid','tgid']))
        observer_jit.task_context=dict(percpu_offset=current_task_offset(a.tree,a.image),
            **{field+'_offset':offsets['task_struct.'+field] for field in ('comm','pid','tgid')})
        if getattr(a,'capture_journal_body',False):
            from tools.eval.composition.journal_memory import observe_journal_hit
            layout=dict(image=a.image,work_function_offset=struct_members(
                a.tree/'inputs'/(a.image+'.vmlinux'),dict(work_struct=['func']))['work_struct.func'],
                offsets=struct_members(a.tree/'inputs'/(a.image+'.vmlinux'),
                    dict(entry_set=['count','code_count','active','published','programs','code_programs','release_work'],
                         delayed_work=['work'],bpf_prog=['aux'],bpf_prog_aux=['id','refcnt'],
                         task_struct=['mm','active_mm'])))
            (out/'journal-body-layout.json').write_text(json.dumps(layout,indent=2)+'\n')
            observer_jit.on_hit=lambda observer,row:observe_journal_hit(observer,row,layout)
        if congestion:
            sock_offsets=congestion['socket_btf_offsets']
            def congestion_hit(observer,row):
                def read(address,width):
                    reply=observer.request(f'm{address:x},{width:x}')
                    return bytes.fromhex(reply)
                observer.register_number('rdi');offset,width=observer.offsets['rdi']
                argument=int.from_bytes(bytes.fromhex(row['registers_reply'][offset*2:(offset+width)*2]),'little')
                candidates=[('rdi',argument)]
                try:candidates.append(('rdi-pointee',int.from_bytes(read(argument,8),'little')))
                except Exception as error:row['socket_argument_error']=repr(error)
                observed=[]
                for source,address in candidates:
                    record=dict(source=source,address=address)
                    try:
                        record.update(family=int.from_bytes(read(address+sock_offsets['sock_common.skc_family'],2),'little'),
                            local_port=int.from_bytes(read(address+sock_offsets['sock_common.skc_num'],2),'little'),
                            peer_port=int.from_bytes(read(address+sock_offsets['sock_common.skc_dport'],2),'big'))
                        record['service']={8080:'nginx',6379:'redis'}.get(record['local_port'])if record['family']==2 else None
                        if 'inet_connection_sock.icsk_ca_ops'in sock_offsets:
                            ops=int.from_bytes(read(address+sock_offsets['inet_connection_sock.icsk_ca_ops'],8),'little')
                            record.update(congestion_ops=ops,congestion_algorithm=read(ops+sock_offsets['tcp_congestion_ops.name'],16).split(b'\0')[0].decode('ascii','replace'))
                    except Exception as error:record['error']=repr(error)
                    observed.append(record)
                row.update(socket_candidates=observed,socket_btf_offsets=sock_offsets,
                           socket_observation_scope='one stopped callback/socket; not proof of all socket ownership')
            observer_jit.on_hit=congestion_hit
        if a.m10_pair:
            membership=struct_members(a.tree/'inputs/native.vmlinux',
                dict(task_struct=['cgroups'],css_set=['dfl_cgrp'],cgroup=['kn'],kernfs_node=['id']))
            def m10_hit(observer,row):
                def read(address,width=8):
                    reply=observer.request(f'm{address:x},{width:x}')
                    return int.from_bytes(bytes.fromhex(reply),'little')
                task=row['observed_task']
                css=read(task+membership['task_struct.cgroups'])
                group=read(css+membership['css_set.dfl_cgrp'])
                node=read(group+membership['cgroup.kn'])
                identity=read(node+membership['kernfs_node.id'])
                side=row['participant'].removeprefix('withdraw-').split('-')[0]
                expected=m10_scopes.get(side)
                row.update(observed_cgroup_id=identity,expected_cgroup_id=expected,
                    task_matches_application=identity==expected if expected is not None else None,
                    m10_membership_offsets=membership)
            observer_jit.on_hit=m10_hit
        options+=['-gdb',f'unix:{observer_jit.path},server=on,wait=off']
    processes=[]; state={}; seen=bytearray(); phase_bytes=bytearray();phase_events=[];stream_progress={}; pinned=[];thread=None; stop=threading.Event();started=threading.Event()
    def callback(process,data):
        nonlocal thread,diagnostic_worker,journal_armed
        if a.within_boot_switches and not pinned:
            from tools.kvm_guest.memory import pin_vcpus
            pinned.extend(pin_vcpus(qmp,list(range(a.guest_vcpus))));(out/'pinning.json').write_text(json.dumps(pinned,indent=2)+'\n')
        seen.extend(data)
        phase_bytes.extend(data)
        while b'\n' in phase_bytes:
            line,_,tail=phase_bytes.partition(b'\n');phase_bytes[:]=tail
            if observer_jit and getattr(a,'capture_journal_body',False) and not journal_armed and line.startswith(b'LOADER_JIT_FUNCTIONS\t'):
                try:
                    metadata=json.loads(line.partition(b'\t')[2])
                    target=next((row for row in metadata.get('functions',())
                                 if row.get('function')=='retained_entry_release_work'),None)
                    if target:
                        journal_armed=True
                        observer_jit.begin(['0','release-journal',str(target['program_id']),
                            format(target['address'],'x'),str(target['length']),'btf_function','0'])
                        observer_jit.row.update(journal_arm_metadata=metadata,
                            controller_pid_known=False,journal_arm_source='LOADER_JIT_FUNCTIONS',
                            observation_population='untimed diagnostic, not another performance estimate')
                        observer_jit.save()
                except Exception as error:
                    (out/'journal-body-arm-error.json').write_text(json.dumps(dict(error=repr(error)))+'\n')
            if line.startswith(b'CS2_SEGMENT '):
                fields=line.decode().split()
                phase_events.append(dict(phase='segment_'+fields[1],segment=int(fields[2]),variant=fields[3],
                    guest_monotonic_ns=int(fields[4]),guest_realtime_ns=int(fields[5]),host_monotonic=time.monotonic(),snapshot=host_snapshot(pinned)))
                (out/'upgrade-markers.json').write_text(json.dumps(phase_events,indent=2)+'\n')
            elif line.startswith(b'CS2_STREAM_STATE '):
                try:record=json.loads(line[len(b'CS2_STREAM_STATE '):])
                except ValueError:continue
                merge_stream_progress(stream_progress,record)
                (out/'stream-progress.json').write_text(json.dumps(stream_progress,indent=2)+'\n')
            elif line.startswith(b'CS2_SWITCH '):
                fields=line.decode(errors='replace').split()
                phase_events.append(dict(host_monotonic=time.monotonic(),phase=fields[1],guest_message=line.decode(errors='replace')))
                (out/'upgrade-markers.json').write_text(json.dumps(phase_events,indent=2)+'\n')
                if diagnostic_directory and fields[1]=='live' and diagnostic_worker is None:
                    from tools.kvm_guest.rip_sampler import sample_rips
                    diagnostic_worker=threading.Thread(target=sample_rips,
                        args=(qmp,20,2,diagnostic_rips,stop),
                        kwargs=dict(interval=.1,records=diagnostic_records,diagnostics=diagnostic_errors))
                    diagnostic_worker.start()
            if line.startswith(b'M10_SCOPE_IDS '):
                fields=line.decode().split();m10_scopes.update(left=int(fields[1]),right=int(fields[2]))
                (out/'m10-scopes.json').write_text(json.dumps(m10_scopes)+'\n')
            if observer_jit and line.startswith(b'COMPOSE_RETIRED_BEGIN '):
                fields=line.decode().split()[1:];observer_jit.begin(fields)
                observer_jit.row.update(composition_phase=fields[1],retirement_watch=True)
                process.stdin.write(('COMPOSE_RETIRED_GO '+fields[1]+'\n').encode());process.stdin.flush()
            elif observer_jit and line==b'COMPOSE_RETIRED_DONE':
                phase=observer_jit.row['participant'];observer_jit.end()
                row=observer_jit.row
                observer_jit.sock.sendall(b'\x03');row['after_watch_stop']=observer_jit.receive()
                row['after_watch_code_reply']=observer_jit.request(f'm{row["address"]:x},10')
                observer_jit.send('c');observer_jit.save()
                process.stdin.write(('COMPOSE_RETIRED_RELEASE '+phase+'\n').encode());process.stdin.flush()
            if observer_jit and line.startswith(b'COMPOSE_WITNESS_BEGIN '):
                fields=line.decode().split()[1:];observer_jit.begin(fields)
                observer_jit.row['composition_phase']=fields[1];observer_jit.row['m10_ordinal']=fields[0]
                process.stdin.write(('COMPOSE_WITNESS_GO '+fields[1]+' '+fields[0]+'\n').encode());process.stdin.flush()
            elif observer_jit and line==b'COMPOSE_WITNESS_DONE':
                phase=observer_jit.row['composition_phase'];ordinal=observer_jit.row['m10_ordinal'];observer_jit.end()
                process.stdin.write(('COMPOSE_WITNESS_RELEASE '+phase+' '+ordinal+'\n').encode());process.stdin.flush()
            elif observer_jit and line==b'COMPOSE_WITNESS_CLOSE':
                if observer_jit.sock is not None:observer_jit.close()
                process.stdin.write(b'COMPOSE_WITNESS_CLOSED\n');process.stdin.flush()
            if observer_jit and line.startswith(b'CS2_WITNESS_BEGIN '):
                fields=line.decode().split()[1:]
                observer_jit.begin(fields)
                process.stdin.write(('CS2_WITNESS_GO '+fields[0]+' '+fields[1]+'\n').encode());process.stdin.flush()
            elif observer_jit and line.startswith(b'CS2_WITNESS_DONE '):
                fields=line.decode().split()[1:]
                observer_jit.end()
                process.stdin.write(('CS2_WITNESS_RELEASE '+' '.join(fields)+'\n').encode());process.stdin.flush()
            elif line.startswith(b'CS2_UPGRADE_DONE'):
                if a.within_boot_switches:phase_events.append(dict(phase='upgrade_done',host_monotonic=time.monotonic()))
                if observer_jit:
                    if getattr(a,'capture_journal_body',False):
                        try:
                            if observer_jit.rows:
                                observer_jit.end();observer_jit.close()
                            elif observer_jit.sock:
                                observer_jit.sock.close()
                        except Exception as error:
                            (out/'journal-body-close-error.json').write_text(json.dumps(dict(error=repr(error)))+'\n')
                    else:observer_jit.close()
                process.stdin.write(b'CS2_UPGRADE_COMPLETE\n');process.stdin.flush()
        if thread is None and b'CS2_NETWORK_READY' in seen:
            started.set()
            def run():
                def notify_started():
                    process.stdin.write(b'CS2_WORKLOAD_START\n');process.stdin.flush()
                def notify_phase(name):
                    process.stdin.write(('CS2_PHASE_READY '+name+'\n').encode());process.stdin.flush()
                def finish_window():
                    process.stdin.write(b'CS2_MEASUREMENT_DONE\n');process.stdin.flush()
                try: state['report']=host_workload(out,ports,a.applications,a.seconds,processes,stop,phase_events,notify_started,
                    a.measured_window,bool(a.package),finish_window,a.switch_hold,bool(a.within_boot_switches),a.within_boot_switches,
                    dict(http_response_bytes=congestion['nginx_response_bytes'],
                         redis_value_bytes=congestion['redis_value_bytes'],redis_key_count=64,
                         fresh_phase_connections=congestion.get('fresh_phase_connections',False))if congestion else None,
                    phase_started=notify_phase if congestion and congestion.get('fresh_phase_connections')else None)
                except Exception as error:
                    state['error']=repr(error); (out/'host-error.json').write_text(json.dumps(state)+'\n')
                finally:
                    try: process.stdin.write(b'CS2_NETWORK_FINISH\n'); process.stdin.flush()
                    except (OSError,ValueError): pass
            thread=threading.Thread(target=run,daemon=True);thread.start()
        del seen[:-128]
    observer=threading.Thread(target=observe_host,args=(out,pinned,started,stop))
    observer.start()
    payload_directory=tempfile.TemporaryDirectory(prefix='segment-payload-',dir='/var/tmp')if a.within_boot_switches else None
    try:
        startup=json.loads(a.update_stream.read_text()).get('startup_seconds',120)if a.update_stream else 120
        guest(out/'staging',out,a.tree/'inputs'/(a.image+'.bzImage'),files,script,'guest',
              memory_mib=a.memory_mib,cpus=a.guest_vcpus,timeout_seconds=max(180,(3*a.seconds if a.congestion_config else a.seconds)+startup),on_serial=callback,
              extra_qemu_args=options,retire_staging=True,staging_root=Path(payload_directory.name)if payload_directory else out/'staging')
    finally:
        stop.set()
        if diagnostic_worker:diagnostic_worker.join()
        if diagnostic_directory:
            (out/'publication-samples.json').write_text(json.dumps(dict(rips=diagnostic_rips,
                records=diagnostic_records,diagnostics=diagnostic_errors),indent=2)+'\n')
            diagnostic_directory.cleanup()
        if segment_directory:segment_directory.cleanup()
        if payload_directory:payload_directory.cleanup()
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
    network_report(a,out,state.get('report',{}),phase_events)


if __name__=='__main__': main()
