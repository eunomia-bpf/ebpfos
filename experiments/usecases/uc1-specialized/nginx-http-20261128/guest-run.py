"""Populate nginx response template and run the unchanged wrk workload."""
import hashlib,json,os,re,socket,struct,subprocess,sys,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from guest_http import response,read_response
from redis_bpf import map_open,map_update,map_lookup,bpf
SERVER='bind'if'bind'in sys.argv[3:]else'haproxy'if'haproxy'in sys.argv[3:]else'unbound'if'unbound'in sys.argv[3:]else'memcached'if'memcached'in sys.argv[3:]else'apache'if'apache'in sys.argv[3:]else'nginx'
PORT=5353 if SERVER in ('unbound','bind')else 11211 if SERVER=='memcached'else 8080
MIX=next((arg.split('=',1)[1]for arg in sys.argv if arg.startswith('memcached-mix=')),None)
def option(name,default):
 return next((arg.split('=',1)[1]for arg in sys.argv if arg.startswith(name+'=')),default)
# Client concurrency and the peer wrk neighbour are explicit: the corrected protocol is a saturating client with the measured service alone in its window.
CONNECTIONS=int(option('connections','32'));PEER=option('peer','0')=='1';SECONDS=int(option('seconds','30'));INTERVAL=option('interval','0');TRACE=option('trace','0');BATCH=option('batch','0')=='1'
JIFFIES=['user','nice','system','idle','iowait','irq','softirq','steal']
OUT=Path('/output');WIRE=b'GET / HTTP/1.1\r\nHost: 127.0.0.1:8080\r\n\r\n'
def read_memcached_response(stream,head=False):
 parts=[]
 while True:
  line=stream.readline()
  if not line:raise RuntimeError('EOF in Memcached response')
  parts.append(line)
  if line.startswith(b'VALUE '):
   length=int(line.split()[3]);data=stream.read(length+2)
   if len(data)!=length+2:raise RuntimeError('short Memcached value')
   parts.append(data)
  else:return b''.join(parts)


def memcached_response(wire,native=False):
 with socket.create_connection(('127.0.0.1',11211),timeout=5)as connection,connection.makefile('rb')as stream:
  if native:
   connection.sendall(b'version\r\n');read_memcached_response(stream)
  connection.sendall(wire);return read_memcached_response(stream)


def response_body(raw):
 if SERVER=='memcached':
  header,rest=raw.split(b'\r\n',1);return rest[:int(header.split()[3])]
 return raw.split(b'\r\n\r\n',1)[1]


def memtier_command(seconds,output):
 command=['memtier_benchmark','--server=127.0.0.1','--port=11211','--protocol=memcache_text',
         '--ratio='+(MIX or'0:1'),'--key-prefix=key:','--key-minimum=1','--key-maximum=1',
         '--threads=4','--clients='+str(CONNECTIONS//4),'--pipeline=1','--test-time='+str(seconds),
         '--json-out-file='+str(output)]
 if MIX:command+=['--data-size=256','--random-data']
 return command


def memtier_metrics(path):
 report=json.loads(path.read_text())['ALL STATS'];values=report['Totals'if MIX else'Gets']
 def tail(row,percent=99):
  return next((value for key,value in row.get('Percentile Latencies',{}).items()if float(key[1:])==percent),None)
 result=dict(requests=values['Count'],service_rps=values['Ops/sec'],service_p99_ms=tail(values),service_p50_ms=tail(values,50),
             hits_per_second=report['Gets'].get('Hits/sec'),misses_per_second=report['Gets'].get('Misses/sec'))
 if MIX:result['operations']={name:dict(count=report[name]['Count'],ops_per_second=report[name]['Ops/sec'],p99_ms=tail(report[name]))for name in ('Sets','Gets')}
 return result


BATCH_EXEC='import os,sys;os.sched_setscheduler(0,os.SCHED_BATCH,os.sched_param(0));os.execvp(sys.argv[1],sys.argv[1:])'
def run_client(command,name,batch=False):
 # wait4 reports the child's own CPU even while a peer client runs beside it.
 # batch: the client and all its threads run SCHED_BATCH (inherited), so a woken thread never preempts the running one at wakeup.
 with (OUT/(name+'.txt')).open('w')as out,(OUT/(name+'.stderr')).open('w')as err:
  child=subprocess.Popen((['/usr/bin/python3.12','-c',BATCH_EXEC]if batch else[])+command,stdout=out,stderr=err);_,status,usage=os.wait4(child.pid,0)
 child.returncode=os.waitstatus_to_exitcode(status)
 return dict(command=command,returncode=child.returncode,client_cpu_seconds=dict(user=usage.ru_utime,system=usage.ru_stime))


def run_wrk(seconds,name):
 return run_client(['wrk','--latency','-t4','-c'+str(CONNECTIONS),'-d'+str(seconds)+'s','http://127.0.0.1:8080/'],name)


def run_memtier(seconds,name):
 client=run_client(memtier_command(seconds,OUT/(name+'.json')),name)
 return dict(**client,**memtier_metrics(OUT/(name+'.json')))


def net_counters():
 # Kernel TCP/IP counters (netstat and snmp tables) as name -> value; the window reports the non-zero deltas.
 out={}
 for table in ('netstat','snmp'):
  lines=Path('/proc/net/'+table).read_text().splitlines()
  for head,values in zip(lines[::2],lines[1::2]):
   out.update({head.split(':')[0]+'.'+key:int(value)for key,value in zip(head.split()[1:],values.split()[1:])if value.lstrip('-').isdigit()})
 return out


def service_measure(result,runner,name,seconds=SECONDS):
 trace_status=None
 if TRACE!='0':
  import stall_trace
  trace_status=stall_trace.start(TRACE)
 before=guest_cpu();net_before=net_counters()
 with open('/dev/console','w')as stream:stream.write('CASE_REALTIME_START\n')
 started=time.monotonic()
 if PEER:
  with ThreadPoolExecutor(max_workers=2)as pool:
   primary=pool.submit(runner,seconds,name);neighbour=pool.submit(run_client,['wrk','--latency','-t4','-c32','-d'+str(seconds)+'s','http://127.0.0.1:8081/'],'nginx-peer')
   commands=[primary.result(),neighbour.result()]
 else:commands=[runner(seconds,name)]
 result.update({key:value for key,value in commands[0].items()if key!='returncode'});result['commands']=commands
 result['benchmark_seconds']=time.monotonic()-started;result['guest_cpu_jiffies']=dict(zip(JIFFIES,[b-a for a,b in zip(before,guest_cpu())]))
 result['peer']=PEER;result['connections']=CONNECTIONS;result['seconds']=seconds
 net_after=net_counters();result['net_counters_delta']={key:net_after[key]-value for key,value in net_before.items()if net_after.get(key,value)!=value}
 if trace_status:stall_trace.finish(OUT,trace_status)
 with open('/dev/console','w')as stream:stream.write('CASE_REALTIME_END\n')
 return next((command['returncode']for command in commands if command['returncode']),0)


def memcached_measure(result):
 return service_measure(result,run_memtier,'memcached')


def seed_memcached():
 started=time.monotonic()
 while True:
  try:
   with socket.create_connection(('127.0.0.1',11211),timeout=5):break
  except ConnectionRefusedError:
   if time.monotonic()-started>=5:raise
   time.sleep(.05)
 value=Path('/tmp/nginx/html/index.html').read_bytes()
 answer=memcached_response(b'set key:1 0 0 '+str(len(value)).encode()+b'\r\n'+value+b'\r\n')
 (OUT/'memcached-seed-response.bin').write_bytes(answer)
 if answer!=b'STORED\r\n':raise RuntimeError('Memcached seed failed')


if SERVER=='memcached':
 WIRE=b'get key:1\r\n';response=memcached_response;read_response=read_memcached_response


def progress(text):
 with open('/dev/console','w') as f:f.write('NGINX_HTTP '+text+'\n')
def stats():
 fd=map_open('uc1_http_stats')
 try:
  text=Path('/sys/devices/system/cpu/possible').read_text().strip();n=0
  for part in text.split(','):
   n+=int(part.split('-')[1])-int(part.split('-')[0])+1 if '-' in part else 1
  values=struct.iter_unpack('QQ',map_lookup(fd,bytes(4),16*n))
  hits=total=0
  for h,b in values:hits+=h;total+=b
  return dict(hits=hits,bytes=total)
 finally:os.close(fd)
def socket_count():
 fd=map_open('uc1_http_sock');count=0;previous=None
 try:
  import ctypes
  while True:
   old=ctypes.create_string_buffer(previous) if previous is not None else None;nxt=ctypes.create_string_buffer(8)
   try:bpf(4,struct.pack('IIQQQ',fd,0,ctypes.addressof(old) if old else 0,ctypes.addressof(nxt),0))
   except OSError as e:
    if e.errno==2:break
    raise
   previous=bytes(nxt);count+=1
  return count
 finally:os.close(fd)
def configure_response(raw,offset=0):
 fd=map_open('uc1_http_config')
 try:map_update(fd,bytes(4),struct.pack('<4I512s8192s21s36s3x',len(WIRE),len(raw),offset,0,WIRE,raw,b'SunMonTueWedThuFriSat',b'JanFebMarAprMayJunJulAugSepOctNovDec'))
 finally:os.close(fd)


def cache_invalidated():
 fd=map_open('uc1_http_config')
 try:return struct.unpack_from('<4I',map_lookup(fd,bytes(4),struct.calcsize('<4I512s8192s21s36s3x')))[3]
 finally:os.close(fd)


def set_wire(value,noreply=False):
 return b'set key:1 0 0 '+str(len(value)).encode()+(b' noreply'if noreply else b'')+b'\r\n'+value+b'\r\n'


def oracle(wire):
 return memcached_response(wire,native=True)if SERVER=='memcached'else response(wire[:-2]+b'X-Native-Oracle: 1\r\n\r\n')
def compare(wire,label,fragment=False):
 attempts=[]
 for attempt in range(5):
  native=oracle(wire)
  with socket.create_connection(('127.0.0.1',PORT),timeout=5) as s:
   if fragment:s.sendall(wire[:10]);time.sleep(.02);s.sendall(wire[10:])
   else:s.sendall(wire)
   with s.makefile('rb') as f:actual=read_response(f,wire.startswith(b'HEAD '))
  (OUT/(label+'-'+str(attempt)+'-native.bin')).write_bytes(native);(OUT/(label+'-'+str(attempt)+'-actual.bin')).write_bytes(actual)
  attempts.append(dict(equal=actual==native,native_sha256=hashlib.sha256(native).hexdigest(),actual_sha256=hashlib.sha256(actual).hexdigest()))
  if actual==native:return attempts
  if SERVER=='memcached':break
  date=lambda data:next(l for l in data.split(b'\r\n') if l.startswith(b'Date: '))
  if date(actual)==date(native):break
 raise RuntimeError('HTTP byte mismatch '+label+' '+repr(attempts))
def trace(start):
 root=Path('/sys/kernel/tracing')
 if start:
  if not (root/'tracing_on').exists():
   subprocess.run(['/bin/busybox','mkdir','-p',str(root)],check=True)
   subprocess.run(['/bin/busybox','mount','-t','tracefs','tracefs',str(root)],check=True)
  (root/'tracing_on').write_text('0');(root/'current_tracer').write_text('nop');(root/'events/enable').write_text('0');(root/'trace').write_text('')
  pids=(OUT/'nginx-pids').read_text().split()
  (root/'events/sched/sched_wakeup/filter').write_text(' || '.join('pid == '+p for p in pids))
  (root/'events/sched/sched_wakeup/enable').write_text('1');(root/'tracing_on').write_text('1')
 else:
  (root/'tracing_on').write_text('0');text=(root/'trace').read_text();(OUT/'fast.trace').write_text(text)
  return sum('sched_wakeup:' in l for l in text.splitlines())

def live_pids():
 running=[]
 for pid in (OUT/'nginx-pids').read_text().split():
  try:
   if Path('/proc/'+pid+'/stat').read_text().rsplit(')',1)[1].split()[0] not in ('Z','X'):running.append(int(pid))
  except (FileNotFoundError,ProcessLookupError):pass
 return running

def shutdown(result,candidate):
  command=['/usr/sbin/apache2','-f','/tmp/apache.conf','-k','graceful-stop']if SERVER=='apache'else['nginx','-p','/tmp/nginx/','-c','/tmp/nginx/nginx.conf','-s','quit']
  if SERVER in ('memcached','unbound','haproxy','bind'):command=['/bin/busybox','kill','-TERM',Path('/tmp/'+SERVER+'.pid').read_text().strip()]
  shutdown=subprocess.run(command,capture_output=True,text=True)
  result['shutdown_returncode']=shutdown.returncode;drain=[];start=time.monotonic()
  while True:
   running=live_pids()
   count=socket_count() if candidate else 0;last=dict(seconds=time.monotonic()-start,running_pids=running,socket_entries=count);drain.append(last)
   (OUT/'shutdown-drain.json').write_text(json.dumps(drain)+'\n')
   if not running and not count:break
   progress('shutdown-drain '+str(len(running))+' processes '+str(count)+' sockets');time.sleep(.05)
  result['shutdown_drain']=last;(OUT/'http-result.json').write_text(json.dumps(result,indent=2)+'\n')

def after_restore():
 result=json.loads((OUT/'http-result.json').read_text())
 try:
  result['after_withdraw_selected']=compare(WIRE,'after-withdraw-selected')
  result['after_withdraw_other']=compare(WIRE.replace(b'GET / ',b'GET /other.dat ',1),'after-withdraw-other')
  result['pids_after_withdraw']=live_pids()
  if result['pids_after_withdraw']!=result['pids_before_withdraw']:raise RuntimeError('nginx PIDs changed through withdrawal')
  result['after_withdraw_returncode']=0
 except Exception as e:
  result.update(returncode=1,after_withdraw_returncode=1,error=repr(e));raise
 finally:shutdown(result,False)

def mutable_oracle(candidate,raw):
 from contextlib import ExitStack
 report=dict(comparisons=[],mismatches=0)
 def check(data,expected,label):
  equal=response_body(data)==expected
  report['comparisons'].append(dict(label=label,equal=equal,expected_value_hex=expected.hex(),actual_response_hex=data.hex()))
  if not equal:
   report['mismatches']+=1;raise RuntimeError('mutable GET mismatch '+label)
 def exchange(pair,wire):
  pair[0].sendall(wire);return read_memcached_response(pair[1])
 try:
  with ExitStack()as stack:
   def connect():
    connection=stack.enter_context(socket.create_connection(('127.0.0.1',11211),timeout=5))
    return connection,stack.enter_context(connection.makefile('rb'))
   legacy=connect();report['legacy_version_hex']=exchange(legacy,b'version\r\n').hex()
   if candidate:configure_response(raw)
   reader=connect();initial=response_body(raw);check(exchange(reader,WIRE),initial,'initial')
   before=stats()if candidate else dict(hits=0,bytes=0)
   for index in range(2):check(exchange(reader,WIRE),initial,'fast-'+str(index))
   after=stats()if candidate else before
   report['two_get_stats_delta']={k:after[k]-before[k]for k in before}
   report['invalid_before_write']=cache_invalidated()if candidate else None
   if candidate and(report['two_get_stats_delta']['hits']!=2 or report['invalid_before_write']):raise RuntimeError('missing cached GETs before SET')
   for index in range(8):
    value=bytes([ord('B')+index])*256;wire=set_wire(value);writer=legacy if index%2==0 else connect()
    if index==1:
     writer[0].sendall(wire[:7]);time.sleep(.02);writer[0].sendall(wire[7:]);answer=read_memcached_response(writer[1])
    else:answer=exchange(writer,wire)
    report.setdefault('set_responses',[]).append(dict(round=index,wire_hex=wire.hex(),answer_hex=answer.hex()))
    if answer!=b'STORED\r\n':raise RuntimeError('mutable SET failed')
    invalid=cache_invalidated()if candidate else None
    report.setdefault('invalid_after_writes',[]).append(invalid)
    if candidate and invalid!=1:raise RuntimeError('SET did not invalidate template')
    check(exchange(reader,WIRE),value,'old-reader-'+str(index));check(exchange(writer,WIRE),value,'writer-'+str(index))
    with ThreadPoolExecutor(max_workers=8)as pool:answers=list(pool.map(lambda _:memcached_response(WIRE),range(32)))
    for item,answer in enumerate(answers):check(answer,value,'fresh-'+str(index)+'-'+str(item))
   next_value=b'J'*256;legacy[0].sendall(WIRE+set_wire(next_value)+WIRE)
   check(read_memcached_response(legacy[1]),value,'pipeline-before')
   if read_memcached_response(legacy[1])!=b'STORED\r\n':raise RuntimeError('pipelined SET failed')
   check(read_memcached_response(legacy[1]),next_value,'pipeline-after')
   legacy[0].sendall(set_wire(b'K'*256,True)+WIRE)
   check(read_memcached_response(legacy[1]),b'K'*256,'noreply-following-GET')
   report['returncode']=0
  return report
 finally:(OUT/'mutable-oracle.json').write_text(json.dumps(report,indent=2)+'\n')


def mutable_main():
 candidate=sys.argv[1]=='candidate';preflight=sys.argv[2]=='preflight'
 result=dict(candidate=candidate,service=SERVER,preflight=preflight,memcached_mix=MIX,returncode=1,integrity_mismatches=0,request_classes=False)
 try:
  initial=Path('/tmp/nginx/html/index.html').read_bytes();raw=oracle(WIRE)
  (OUT/'nginx-template.bin').write_bytes(raw)
  if response_body(raw)!=initial:raise RuntimeError('initial Memcached value differs from fixture')
  result['before_bytes']=[dict(equal=True,native_response_hex=raw.hex())]
  if preflight:
   result['mutable_oracle']=mutable_oracle(candidate,raw)
   result['client_preflight']=run_memtier(1,'memcached-preflight')
   if result['client_preflight']['returncode']:raise RuntimeError('mixed client preflight failed')
  else:
   if candidate:configure_response(raw)
   before=stats()if candidate else dict(hits=0,bytes=0)
   rc=memcached_measure(result);after=stats()if candidate else before
   result['benchmark_stats_delta']={k:after[k]-before[k]for k in before}
   result['fast_path_share']=result['benchmark_stats_delta']['hits']/result['requests']if result['requests']else None
   result['benchmark_returncode']=rc
   if rc:raise RuntimeError('mixed memtier failed')
  result['cache_invalidated']=cache_invalidated()if candidate else None
  if candidate and result['cache_invalidated']!=1:raise RuntimeError('mixed writes did not retire template')
  native=oracle(WIRE);actual=memcached_response(WIRE)
  result['after_bytes']=[dict(equal=actual==native,native_response_hex=native.hex(),actual_response_hex=actual.hex())]
  result['integrity_mismatches']=int(actual!=native)
  if actual!=native:raise RuntimeError('mutable final value differs from native oracle')
  result['returncode']=0
 except Exception as error:result['error']=repr(error);raise
 finally:shutdown(result,candidate)


def dns_wire(identifier=0x4242,kind=1,name='benchmark.test.',flags=0x100):
 question=b''.join(bytes([len(label)])+label.encode()for label in name.rstrip('.').split('.'))+b'\0'+struct.pack('!HH',kind,1)
 packet=struct.pack('!6H',identifier,flags,1,0,0,0)+question
 return struct.pack('!H',len(packet))+packet


def read_dns_response(stream):
 prefix=stream.read(2)
 if len(prefix)!=2:raise RuntimeError('short DNS TCP prefix')
 length=struct.unpack('!H',prefix)[0];packet=stream.read(length)
 if len(packet)!=length:raise RuntimeError('short DNS TCP packet')
 return prefix+packet


def dns_response(wire,native=False):
 with socket.create_connection(('127.0.0.1',5353),timeout=5)as connection,connection.makefile('rb')as stream:
  if native:
   # Different type permanently delegates this same socket before the oracle.
   connection.sendall(dns_wire(kind=28));read_dns_response(stream)
  connection.sendall(wire);return read_dns_response(stream)


def guest_cpu():
 return [int(v)for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]


def run_dnsperf(seconds,name):
 # 16 connections with one outstanding query each: enough concurrency that the client does not pace a 4-vCPU guest's server, and no pipelining (pipelined input is delegated to the service by the component).
 command=['dnsperf','-m','tcp','-s','127.0.0.1','-p','5353','-d','/tmp/dns-queries.txt','-l',str(seconds),'-T','4','-c','16','-q','16','-O','latency-histogram']+(['-S',INTERVAL]if INTERVAL!='0'else[])
 client=run_client(command,name,batch=BATCH);rc=client['returncode']
 text=(OUT/(name+'.txt')).read_text()
 def number(label):
  found=re.search(re.escape(label)+r'\s*:\s*([0-9]+(?:\.[0-9]+)?)',text,re.I)
  return float(found[1])if found else None
 completed=number('Queries completed');qps=number('Queries per second')
 if completed is None or qps is None:raise RuntimeError('missing DNSperf official statistics')
 latency={key:number(label)for key,label in [('mean_seconds','Average Latency (s)'),('minimum_seconds','Min Latency (s)'),('maximum_seconds','Max Latency (s)'),('stddev_seconds','Latency StdDev (s)')]}
 # Vendor versions combine minimum/maximum on one line; retain the raw text.
 combined=re.search(r'\(min ([0-9.]+), max ([0-9.]+)\)',text,re.I)
 if combined:latency.update(minimum_seconds=float(combined[1]),maximum_seconds=float(combined[2]))
 result=dict(command=command,returncode=rc,requests=int(completed),service_rps=qps,service_p99_ms=None,
             client_cpu_seconds=client['client_cpu_seconds'],
             latency=latency,queries_sent=number('Queries sent'),queries_lost=number('Queries lost'),queries_interrupted=number('Queries interrupted'),response_codes=next((line.split(':',1)[1].strip()for line in text.splitlines()if 'Response codes:'in line),None))


 if SERVER in ('bind','unbound'):
  result['response_code_counts']={name:int(count)for name,count in re.findall(r'([A-Z]+) (\d+) \(',result['response_codes']or'')}
  block=text.split('Latency bucket (s):   answer count',1)[1].split('\n\n',1)[0]
  buckets=[(float(lo)*1000,float(hi)*1000,int(count))for lo,hi,count in re.findall(r'^\s*([0-9.]+) - ([0-9.]+):\s*(\d+)',block,re.M)]
  population=sum(row[2]for row in buckets)
  if population!=int(completed):raise RuntimeError('DNSperf answer histogram/completed mismatch')
  bounds={}
  for percent in [50,99]:
   rank=(population*percent+99)//100;total=0
   for lo,hi,count in buckets:
    total+=count
    if total>=rank:bounds['p'+str(percent)]=[lo,hi];break
  result.update(service_p50_ms=bounds['p50'][1],service_p99_ms=bounds['p99'][1],
   latency_percentile_bounds_ms=bounds,latency_percentile_population=population,
   latency_percentile_scope='official answer histogram intervals; scalar fields are upper bounds')
 return result


def dns_compare(wire,label,fragment=False,pipeline=False):
 wires=[wire,dns_wire(identifier=0x1234)]if pipeline else[wire]
 expected=[dns_response(item,native=True)for item in wires]
 with socket.create_connection(('127.0.0.1',5353),timeout=5)as connection,connection.makefile('rb')as stream:
  request=b''.join(wires)
  if fragment:connection.sendall(request[:5]);time.sleep(.02);connection.sendall(request[5:])
  else:connection.sendall(request)
  actual=[read_dns_response(stream)for _ in wires]
 report=[dict(equal=a==e,native_response_hex=e.hex(),actual_response_hex=a.hex())for a,e in zip(actual,expected)]
 (OUT/(label+'.json')).write_text(json.dumps(report,indent=2)+'\n')
 if actual!=expected:raise RuntimeError('DNS byte mismatch '+label)
 return report


def dns_main():
 global WIRE
 WIRE=dns_wire();candidate=sys.argv[1]=='candidate';preflight=sys.argv[2]=='preflight'
 result=dict(candidate=candidate,service=SERVER,preflight=preflight,returncode=1,integrity_mismatches=0,request_classes=False)
 try:
  raw=dns_response(WIRE,native=True);(OUT/'dns-template.bin').write_bytes(raw)
  if len(raw)>8192 or raw[2:4]!=WIRE[2:4]or len(raw)<14:raise RuntimeError('unexpected Native DNS template')
  if SERVER=='bind':
   ident,flags,questions,answers,authority,additional=struct.unpack('!6H',raw[2:14])
   record=struct.pack('!HHIH',1,1,3600,4)+socket.inet_aton('192.0.2.7')
   if flags&15 or not(flags&0x8000) or questions!=1 or answers!=1 or record not in raw:
    raise RuntimeError('Native BIND fixture is not the expected positive A answer')
   result['native_zone_oracle']=dict(rcode=flags&15,answers=answers,expected_a='192.0.2.7',ttl=3600)
  if candidate:configure_response(raw)
  result['before_bytes']=dns_compare(WIRE,'dns-before')
  if preflight:
   with socket.create_connection(('127.0.0.1',5353),timeout=5)as connection,connection.makefile('rb')as stream:
    connection.sendall(WIRE);read_dns_response(stream)
    before=stats()if candidate else dict(hits=0,bytes=0);answers=[]
    for identifier in [0,65535]:
     wire=dns_wire(identifier=identifier);native=dns_response(wire,native=True)
     connection.sendall(wire);actual=read_dns_response(stream)
     answers.append(dict(identifier=identifier,equal=actual==native,native_hex=native.hex(),actual_hex=actual.hex()))
     if actual!=native:raise RuntimeError('DNS transaction-ID byte mismatch')
    after=stats()if candidate else before
   result['two_get_stats_delta']={k:after[k]-before[k]for k in before};result['dynamic_ids']=answers
   if candidate and result['two_get_stats_delta']['hits']!=2:raise RuntimeError('missing actual dynamic-ID fast replies')
   forms=dict(aaaa=dns_wire(kind=28),missing=dns_wire(name='missing.benchmark.test.'),flags=dns_wire(flags=0))
   result['fallbacks']={name:dns_compare(wire,'dns-'+name)for name,wire in forms.items()}
   result['fragment']=dns_compare(WIRE,'dns-fragment',fragment=True)
   result['pipeline']=dns_compare(WIRE,'dns-pipeline',pipeline=True)
   result['client_preflight']=run_dnsperf(1,'dnsperf-preflight')
   if result['client_preflight']['returncode']:raise RuntimeError('DNSperf preflight failed')
  else:
   before=stats()if candidate else dict(hits=0,bytes=0)
   rc=service_measure(result,run_dnsperf,'dnsperf');after=stats()if candidate else before
   result['benchmark_stats_delta']={k:after[k]-before[k]for k in before}
   result['fast_path_share']=result['benchmark_stats_delta']['hits']/result['requests']if result['requests']else None
   result['benchmark_returncode']=rc
   if rc:raise RuntimeError('DNSperf failed')
  result['after_bytes']=dns_compare(WIRE,'dns-after');result['returncode']=0
 except Exception as error:result.update(error=repr(error),integrity_mismatches=1);raise
 finally:shutdown(result,candidate)


def wrk_metrics(path):
 text=path.read_text();rate=re.search(r'Requests/sec:\s+([\d.]+)',text)
 def latency(percent):
  found=re.search(r'^\s*'+str(percent)+r'%\s+([\d.]+)(us|ms|s)',text,re.M)
  return float(found[1])*{'us':.001,'ms':1,'s':1000}[found[2]]if found else None
 return dict(service_rps=float(rate[1]),service_p50_ms=latency(50),service_p99_ms=latency(99),errors=re.findall(r'Socket errors:.*|Non-2xx or 3xx responses:.*',text))


def sweep_main():
 # Native arm only: each level is a 10 s window of the service alone, two ascending passes.
 global CONNECTIONS
 rows=[]
 for round in range(2):
  for level in (16,32,64,128,256,512):
   CONNECTIONS=level;name='sweep-%d-%d'%(round,level);before=guest_cpu()
   client=(run_memtier if SERVER=='memcached'else run_wrk)(10,name);after=guest_cpu()
   row=dict(round=round,connections=level,returncode=client['returncode'],client_cpu_seconds=client['client_cpu_seconds'],guest_cpu_jiffies=dict(zip(JIFFIES,[b-a for a,b in zip(before,after)])))
   row.update({key:value for key,value in client.items()if key.startswith('service_')or key.endswith('_per_second')}if SERVER=='memcached'else wrk_metrics(OUT/(name+'.txt')))
   rows.append(row);progress('sweep '+json.dumps(row));time.sleep(3)
 (OUT/'sweep-result.json').write_text(json.dumps(dict(service=SERVER,window_seconds=10,rows=rows),indent=2)+'\n')
 return 0 if all(not row['returncode']for row in rows)else 1


def main():
 if sys.argv[2]=='sweep':raise SystemExit(sweep_main())
 if SERVER=='haproxy':
  import haproxy_guest
  return haproxy_guest.main(sys.modules[__name__])
 if SERVER in ('unbound','bind'):return dns_main()
 if MIX:return mutable_main()
 candidate=sys.argv[1]=='candidate';preflight=sys.argv[2]=='preflight';classes=len(sys.argv)>3 and sys.argv[3]=='request-classes';result=dict(candidate=candidate,service=SERVER,preflight=preflight,returncode=1)
 try:
  file=Path('/tmp/nginx/html/index.html');initial=file.read_bytes();result['file_sha256_before']=hashlib.sha256(initial).hexdigest()
  raw=oracle(WIRE);(OUT/'nginx-template.bin').write_bytes(raw)
  body=response_body(raw);header=raw.split(b'\r\n\r\n',1)[0]
  if body!=initial or len(initial)!=(256 if SERVER=='memcached'else 4096):raise RuntimeError('native template/file mismatch')
  offset=0 if SERVER=='memcached'else raw.index(b'Date: ')+6
  if len(raw)>8192 or len(WIRE)>512 or (SERVER!='memcached'and raw[offset+29:offset+31]!=b'\r\n'):raise RuntimeError('unexpected native template domain')
  if candidate:configure_response(raw,offset)
  result['request_classes']=classes
  other_wire=WIRE.replace(b'GET / ',b'GET /other.dat ',1)
  if classes:result['other_before_bytes']=compare(other_wire,'other-before')
  result['before_bytes']=compare(WIRE,'before')
  if preflight:
   with socket.create_connection(('127.0.0.1',PORT),timeout=5) as s,s.makefile('rb') as f:
    s.sendall(WIRE);read_response(f)
    before=stats() if candidate else dict(hits=0,bytes=0)
    trace(True)
    for i in range(2):
     s.sendall(WIRE);data=read_response(f)
     (OUT/('fast-'+str(i)+'.bin')).write_bytes(data)
     if response_body(data)!=initial:raise RuntimeError('fast reply body mismatch')
    result['two_get_worker_wakeups']=trace(False)
    result['wakeup_scope']='recorded process leader IDs only; worker TIDs not fully covered'
    after=stats() if candidate else before
    result['two_get_stats_delta']={k:after[k]-before[k] for k in before}
    if candidate and result['two_get_stats_delta']['hits']!=2:raise RuntimeError('missing actual fast replies')
   forms={}
   if SERVER!='memcached':forms=dict(head=WIRE.replace(b'GET ',b'HEAD ',1),query=WIRE.replace(b'GET / ',b'GET /?x=1 ',1),other_file=WIRE.replace(b'GET / ',b'GET /missing ',1),host=WIRE.replace(b'127.0.0.1:8080',b'localhost:8080'),extra=WIRE[:-2]+b'X-Test: yes\r\n\r\n',range=WIRE[:-2]+b'Range: bytes=0-15\r\n\r\n',conditional=WIRE[:-2]+b'If-None-Match: '+next(l.split(b': ',1)[1] for l in header.split(b'\r\n') if l.startswith(b'ETag: '))+b'\r\n\r\n')
   if SERVER=='memcached':forms=dict(miss=b'get missing\r\n',multi=b'get key:1 missing\r\n',duplicate=b'get key:1 key:1\r\n',version=b'version\r\n',cas=b'gets key:1\r\n')
   result['fallbacks']={name:compare(wire,name) for name,wire in forms.items()};result['fragment']=compare(WIRE,'fragment',True)
   if SERVER=='memcached':
    before=stats()if candidate else dict(hits=0,bytes=0)
    result['client_preflight']=run_memtier(1,'memcached-preflight')
    after=stats()if candidate else before
    result['client_preflight_stats_delta']={k:after[k]-before[k]for k in before}
    if result['client_preflight']['returncode']:raise RuntimeError('memtier preflight failed')
  else:
   before=stats() if candidate else dict(hits=0,bytes=0)
   def bench(item):
    name,url=item;command=['wrk','--latency','-t2','-c16','-d30s','http://127.0.0.1:8080/'+url]
    with (OUT/(name+'.txt')).open('w')as out,(OUT/(name+'.stderr')).open('w')as err:
     return dict(command=command,returncode=subprocess.run(command,stdout=out,stderr=err).returncode)
   if SERVER=='memcached':rc=memcached_measure(result)
   else:
    if classes:
     with open('/dev/console','w')as f:f.write('CASE_REALTIME_START\n')
     start=time.monotonic()
     with ThreadPoolExecutor(max_workers=2)as pool:measured=list(pool.map(bench,[('nginx',''),('nginx-other','other.dat')]))
     result['commands']=measured;rc=next((r['returncode']for r in measured if r['returncode']),0)
     result['benchmark_seconds']=time.monotonic()-start
     with open('/dev/console','w')as f:f.write('CASE_REALTIME_END\n')
    else:
     rc=service_measure(result,run_wrk,'nginx')
   after=stats() if candidate else before;result['benchmark_stats_delta']={k:after[k]-before[k]for k in before}
   if SERVER!='memcached':
    text=(OUT/'nginx.txt').read_text();result['requests']=int(re.search(r'(\d+) requests in',text)[1])
   result['fast_path_share']=result['benchmark_stats_delta']['hits']/result['requests']if result['requests']else None
   result['benchmark_returncode']=rc
   if rc:raise RuntimeError('wrk failed')
  if classes:
   result['other_after_bytes']=compare(other_wire,'other-after')
   if Path('/tmp/nginx/html/other.dat').read_bytes()!=bytes(range(256))*32:raise RuntimeError('other file changed')
  result['after_bytes']=compare(WIRE,'after');result['file_sha256_after']=hashlib.sha256(file.read_bytes()).hexdigest();result['integrity_mismatches']=int(file.read_bytes()!=initial)
  if result['integrity_mismatches']:raise RuntimeError('file changed')
  result['returncode']=0
 except Exception as e:result['error']=repr(e);raise
 finally:
  if classes:
   while candidate and socket_count():time.sleep(.05)
   result['pre_withdraw_socket_entries']=socket_count() if candidate else 0
   result['pids_before_withdraw']=live_pids()
   (OUT/'http-result.json').write_text(json.dumps(result,indent=2)+'\n')
  else:shutdown(result,candidate)
if __name__=='__main__':
 if sys.argv[1]=='seed':seed_memcached()
 elif sys.argv[1]=='warm':raise SystemExit(run_dnsperf(5,'dns-warm')['returncode']if SERVER in ('unbound','bind')else subprocess.run(memtier_command(5,OUT/'memcached-warm.json')).returncode)
 elif sys.argv[1]=='after-restore':after_restore()
 else:main()
