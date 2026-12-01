"""Populate the fixed GET snapshot from Redis and run the retained client."""
import csv,ctypes,hashlib,json,os,resource,socket,struct,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
OUT=Path('/output')
BINARY=bytes(range(16));BINARY_VALUE=bytes(range(256))
def option(name,default):
 return next((arg.split('=',1)[1]for arg in sys.argv if arg.startswith(name+'=')),default)
CONNECTIONS=int(option('connections','32'))
JIFFIES=['user','nice','system','idle','iowait','irq','softirq','steal']
def benchmark_command(tests,requests,connections):
 return ['redis-benchmark','-h','127.0.0.1','-p','6379','--threads','4','--seed','42','-t',tests,'-n',str(requests),'-c',str(connections),'-r','100000','-d','256','--csv']
COMMAND=benchmark_command('set,get',1000000,CONNECTIONS)
def guest_cpu():
 return [int(v)for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]
def window_cpu(before,child_before):
 child=resource.getrusage(resource.RUSAGE_CHILDREN)
 return dict(client_cpu_seconds=dict(user=child.ru_utime-child_before.ru_utime,system=child.ru_stime-child_before.ru_stime),guest_cpu_jiffies=dict(zip(JIFFIES,[b-a for a,b in zip(before,guest_cpu())])))
def sweep():
 # Native arm only: each level is a GET window of Redis alone, two ascending passes.
 rows=[]
 for round in range(2):
  for level in (16,32,64,128,256,512):
   name='sweep-%d-%d'%(round,level);before,child_before=guest_cpu(),resource.getrusage(resource.RUSAGE_CHILDREN)
   with (OUT/(name+'.csv')).open('w') as out,(OUT/(name+'.stderr')).open('w') as err:rc=subprocess.run(benchmark_command('get',300000,level),stdout=out,stderr=err).returncode
   row=dict(round=round,connections=level,returncode=rc,**window_cpu(before,child_before))
   for entry in csv.DictReader((OUT/(name+'.csv')).open()):
    if entry.get('test')=='GET':row.update(service_rps=float(entry['rps']),service_p50_ms=float(entry['p50_latency_ms']),service_p99_ms=float(entry['p99_latency_ms']))
   rows.append(row);progress('sweep '+json.dumps(row));time.sleep(3)
 (OUT/'sweep-result.json').write_text(json.dumps(dict(service='redis',window_seconds=None,requests=300000,rows=rows),indent=2)+'\n')
 return 0 if all(not row['returncode']for row in rows)else 1
def progress(text):
 with open('/dev/console','w') as f:f.write('REDIS_GET '+text+'\n')
def connect():
 s=socket.socket();s.connect(('127.0.0.1',6379));return s,s.makefile('rb')
def request(*args):
 return b'*'+str(len(args)).encode()+b'\r\n'+b''.join(b'$'+str(len(a)).encode()+b'\r\n'+a+b'\r\n' for a in args)
def response(f):
 line=f.readline()
 if not line:raise RuntimeError('Redis closed before reply')
 if line.startswith(b'$'):
  n=int(line[1:-2])
  if n<0:return line,None
  data=f.read(n+2)
  if len(data)!=n+2 or data[-2:]!=b'\r\n':raise RuntimeError('short bulk reply')
  return line+data,data[:-2]
 return line,line[1:-2]
def command(*args):
 s,f=connect()
 try:s.sendall(request(*args));return response(f)
 finally:f.close();s.close()
def calls():
 _,data=command(b'INFO',b'commandstats')
 for line in data.splitlines():
  if line.startswith(b'cmdstat_get:'):return int(line.split(b'calls=')[1].split(b',')[0])
 return 0
libc=ctypes.CDLL(None,use_errno=True);libc.syscall.restype=ctypes.c_long
def bpf(cmd,data):
 buf=ctypes.create_string_buffer(data)
 rc=libc.syscall(321,cmd,ctypes.byref(buf),len(data))
 if rc<0:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
 return rc
def map_open(name):
 path=ctypes.create_string_buffer(('/sys/fs/bpf/'+name).encode())
 return bpf(7,struct.pack('QII',ctypes.addressof(path),0,0))
def map_update(fd,key,value):
 k=ctypes.create_string_buffer(key);v=ctypes.create_string_buffer(value)
 bpf(2,struct.pack('IIQQQ',fd,0,ctypes.addressof(k),ctypes.addressof(v),0))
def map_lookup(fd,key,size):
 k=ctypes.create_string_buffer(key);v=ctypes.create_string_buffer(size)
 bpf(1,struct.pack('IIQQQ',fd,0,ctypes.addressof(k),ctypes.addressof(v),0));return bytes(v)
def map_info(fd):
 buf=ctypes.create_string_buffer(128)
 bpf(15,struct.pack('IIQ',fd,128,ctypes.addressof(buf)))
 return dict(zip(['type','id','key_size','value_size','max_entries','flags'],struct.unpack_from('6I',buf)))
def snapshot(fd=None):
 def shard(part):
  result={};s,f=connect()
  try:
   # PING delegates and permanently blocks acceleration on this connection,
   # keeping the snapshot/integrity oracle on Redis's actual path.
   s.sendall(request(b'PING'));response(f)
   keys=[('key:%012d'%i).encode() for i in range(part,100000,4)]
   if part==0:keys.append(BINARY)
   for begin in range(0,len(keys),256):
    batch=keys[begin:begin+256];s.sendall(b''.join(request(b'GET',k) for k in batch))
    for k in batch:
     reply,value=response(f);result[k]=value
     if fd is not None and len(reply)==264 and value is not None and len(value)==256:map_update(fd,k,reply)
   return result
  finally:f.close();s.close()
 with ThreadPoolExecutor(max_workers=4) as pool:parts=list(pool.map(shard,range(4)))
 result={k:v for p in parts for k,v in p.items()}
 progress('snapshot '+str(len(result)))
 return result
def digest(data):
 h=hashlib.sha256()
 for k,v in sorted(data.items()):h.update(k+struct.pack('i',-1 if v is None else len(v))+(v or b''))
 return h.hexdigest()

def socket_state():
 fd=map_open('uc1_redis_sock');states=[];previous=None
 try:
  while True:
   old=ctypes.create_string_buffer(previous) if previous is not None else None
   nxt=ctypes.create_string_buffer(8)
   try:bpf(4,struct.pack('IIQQQ',fd,0,ctypes.addressof(old) if old else 0,ctypes.addressof(nxt),0))
   except OSError as e:
    if e.errno==2:break
    raise
   previous=bytes(nxt);v=map_lookup(fd,previous,600)
   blocked,pending,sent,consumed,hits=struct.unpack_from('4IQ',v)
   states.append(dict(socket_key=previous.hex(),blocked=blocked,pending=pending,sent=sent,consumed=consumed,hits=hits))
 finally:os.close(fd)
 return states
def trace_fast(start):
 root=Path('/sys/kernel/tracing')
 if not (root/'tracing_on').exists():
  subprocess.run(['/bin/busybox','mkdir','-p',str(root)],check=True)
  subprocess.run(['/bin/busybox','mount','-t','tracefs','tracefs',str(root)],check=True)
 if start:
  (root/'tracing_on').write_text('0');(root/'current_tracer').write_text('nop')
  (root/'events/enable').write_text('0');(root/'trace').write_text('')
  pid=(OUT/'redis-server-pids').read_text().split()[0]
  (root/'events/sched/sched_wakeup/filter').write_text('pid == '+pid)
  (root/'events/sched/sched_wakeup/enable').write_text('1');(root/'tracing_on').write_text('1')
 else:
  (root/'tracing_on').write_text('0');text=(root/'trace').read_text()
  (OUT/'preflight-fast.trace').write_text(text)
  count=sum('sched_wakeup:'in l for l in text.splitlines())
  (OUT/'preflight-fast.json').write_text(json.dumps(dict(redis_wakeup_events=count,scope='two binary GETs;periodic Redis timers may also wake it')))
def witness(candidate):
 before=calls();s,f=connect()
 trace_fast(True)
 try:
  for _ in range(2):
   s.sendall(request(b'GET',BINARY));_,value=response(f)
   if value!=BINARY_VALUE:raise RuntimeError('binary fast GET value mismatch')
  trace_fast(False)
  fast_calls=calls()-before;states=socket_state() if candidate else []
  if candidate and (fast_calls!=0 or sum(x['hits'] for x in states)<2):raise RuntimeError('no actual kernel cache hit witness')
  s.sendall(request(b'PING'));_,value=response(f)
  if value!=b'PONG':raise RuntimeError('unsupported PING fallback mismatch')
  s.sendall(request(b'GET',BINARY));_,value=response(f)
  if value!=BINARY_VALUE:raise RuntimeError('GET after PING fallback mismatch')
 finally:f.close();s.close()
 s,f=connect()
 try:
  wire=request(b'GET',BINARY);s.sendall(wire[:18]);time.sleep(.02);s.sendall(wire[18:])
  _,value=response(f)
  if value!=BINARY_VALUE:raise RuntimeError('fragmented GET fallback mismatch')
 finally:f.close();s.close()
 return dict(first_two_get_redis_calls=fast_calls,after_fallback_get_redis_calls=calls()-before,binary_integrity=True,unsupported_fallback=True,fragment_fallback=True,socket_state=states,short_send_forced=False)
def main():
 if sys.argv[1]=='seed':
  _,reply=command(b'SET',BINARY,BINARY_VALUE)
  if reply!=b'OK':raise RuntimeError('binary witness preparation failed')
  prefill=COMMAND.copy();prefill[prefill.index('set,get')]='set'
  with (OUT/'redis-prefill.csv').open('w') as out,(OUT/'redis-prefill.stderr').open('w') as err:
   worker=subprocess.Popen(prefill,stdout=out,stderr=err)
   while worker.poll() is None:
    try:worker.wait(timeout=5)
    except subprocess.TimeoutExpired:progress('prefill-running')
   if worker.returncode:raise RuntimeError('seeded SET prefill failed')
  return
 if sys.argv[2]=='sweep':raise SystemExit(sweep())
 candidate=sys.argv[1]=='candidate';preflight=sys.argv[2]=='preflight'
 COMMAND[COMMAND.index('set,get')]='get'
 fd=map_open('uc1_redis_cache') if candidate else None
 result=dict(candidate=candidate,preflight=preflight,command=COMMAND)
 try:
  before=snapshot(fd);result.update(snapshot_entries=len(before),snapshot_digest=digest(before),table_entries=sum(v is not None and len(v)==256 for v in before.values()),map_info=map_info(fd) if candidate else None)
  if preflight:
   result['witness']=witness(candidate)
   after=snapshot();result['after_snapshot_digest']=digest(after)
   result['integrity_mismatches']=sum(before[k]!=after[k]for k in before)
   if result['integrity_mismatches']:raise RuntimeError('snapshot mismatch')
   result['returncode']=0
   return
  result['redis_get_before']=calls()
  progress('benchmark-start')
  with open('/dev/console','w') as f:f.write('CASE_REALTIME_START\n')
  start=time.monotonic();before_cpu,child_before=guest_cpu(),resource.getrusage(resource.RUSAGE_CHILDREN)
  with (OUT/'redis.csv').open('w') as out,(OUT/'redis.stderr').open('w') as err:
   worker=subprocess.Popen(COMMAND,stdout=out,stderr=err)
   while worker.poll() is None:
    try:worker.wait(timeout=5)
    except subprocess.TimeoutExpired:progress('get-calls '+str(calls()))
   result['benchmark_returncode']=worker.returncode
  result['benchmark_seconds']=time.monotonic()-start;result.update(window_cpu(before_cpu,child_before),connections=CONNECTIONS,peer=False)
  with open('/dev/console','w') as f:f.write('CASE_REALTIME_END\n')
  result['redis_get_after']=calls();result['redis_get_delta']=result['redis_get_after']-result['redis_get_before'];result['kernel_get_replies']=1000000-result['redis_get_delta'] if candidate else 0
  after=snapshot();result['after_snapshot_digest']=digest(after);result['integrity_mismatches']=sum(before[k]!=after[k] for k in before)
  result['current_socket_state']=socket_state() if candidate else []
  if result['benchmark_returncode'] or result['integrity_mismatches']:raise RuntimeError('benchmark/integrity failed')
  if preflight and candidate and result['kernel_get_replies']<=0:raise RuntimeError('retained benchmark did not reach fast GET path')
  result['returncode']=0
 except Exception as e:
  result.update(returncode=1,error=repr(e));raise
 finally:
  (OUT/'get-result.json').write_text(json.dumps(result,indent=2)+'\n')
  shutdown=subprocess.run(['redis-cli','shutdown','nosave'],capture_output=True,text=True)
  (OUT/'redis-shutdown.json').write_text(json.dumps(dict(returncode=shutdown.returncode,stdout=shutdown.stdout,stderr=shutdown.stderr))+'\n')
  # shutdown's command reply is not completion of process/socket teardown.
  # Retain the loaded graphs until Redis is stopped and installed callbacks
  # have gone through the existing close restoration/state removal.
  drain=[];start=time.monotonic()
  while True:
   running=[]
   for pid in (OUT/'redis-server-pids').read_text().split():
    try:
     state=Path('/proc/'+pid+'/stat').read_text().rsplit(')',1)[1].split()[0]
     if state not in ('Z','X'):running.append(int(pid))
    except FileNotFoundError:pass
   states=socket_state() if fd is not None else []
   drain.append(dict(seconds=time.monotonic()-start,running_pids=running,socket_entries=len(states)))
   (OUT/'shutdown-drain.json').write_text(json.dumps(drain)+'\n')
   if not running and not states:break
   progress('shutdown-drain '+str(len(running))+' processes '+str(len(states))+' sockets')
   time.sleep(.05)
  (OUT/'socket-after-shutdown.json').write_text(json.dumps(states)+'\n')
  if fd is not None:os.close(fd)
if __name__=='__main__':main()
