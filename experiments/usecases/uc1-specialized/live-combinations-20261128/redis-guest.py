"""Retained Redis component: one continuous switch or simultaneous two cgroups."""
import ctypes,importlib.util,json,os,signal,socket,struct,subprocess,sys,threading,time,traceback
from pathlib import Path
from observer import RedisHDR
OUT=Path('/output');MODE=sys.argv[1] if len(sys.argv)>1 else 'midrun'
def engine(port):
 spec=importlib.util.spec_from_file_location('redis_'+str(port),'/redis_bpf.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 def connect():
  s=socket.create_connection(('127.0.0.1',port),timeout=30);return s,s.makefile('rb')
 g.connect=connect;g.COMMAND[g.COMMAND.index('-p')+1]=str(port);g.OUT=OUT/('redis-'+str(port));g.OUT.mkdir(exist_ok=True);return g
G=engine(6379)
def cache_off():
 fd=G.map_open('uc1_redis_cache');keys=(OUT/'cache-keys.bin').read_bytes()
 try:
  for begin in range(0,len(keys),16*4096):
   data=keys[begin:begin+16*4096];buf=ctypes.create_string_buffer(data);G.bpf(27,struct.pack('QQQQIIQQ',0,0,ctypes.addressof(buf),0,len(data)//16,fd,0,0))
 finally:os.close(fd)
 while G.socket_state():time.sleep(.005)
def lease():
 fd=G.map_open('uc1_redis_cache')
 try:snap=G.snapshot(fd)
 finally:os.close(fd)
 (OUT/'cache-keys.bin').write_bytes(b''.join(k for k,v in snap.items()if v is not None and len(v)==256));(OUT/'lease-ready').write_text(str(time.monotonic()))
 while not (OUT/'withdraw').exists():time.sleep(.01)
def client(port):
 while not (OUT/'go').exists():time.sleep(.001)
 g=engine(port);cmd=g.COMMAND.copy();cmd[cmd.index('set,get')]='get';cmd[cmd.index('-n')+1]='2147483647';os.execvp(cmd[0],cmd)
def main():
 dual=MODE=='dual';engines={6379:G}
 if dual:engines[6380]=engine(6380)
 result=dict(returncode=1,mode=MODE,request_cap=2147483647,stop_reason='91-second duration; SIGINT to retained client, no reconnect/restart');events=[];errors=[];clients={};loader=None;start=None
 def record(event,**fields):
  events.append(dict(event=event,monotonic=time.monotonic(),**fields));(OUT/'redis-events.json').write_text(json.dumps(events,indent=2)+'\n')
 snapshots={}
 def check(phase):
  for port,g in engines.items():
   before=g.calls();snap=g.snapshot();after=g.calls();digest=g.digest(snap)
   if phase=='before':snapshots[port]=snap
   mismatch=sum(v!=snapshots[port][k]for k,v in snap.items());result.setdefault('checks',[]).append(dict(phase=phase,port=port,entries=len(snap),digest=digest,mismatches=mismatch,native_get_interval_delta=after-before,oracle_get_requests=len(snap),monotonic=time.monotonic()))
   if mismatch:raise RuntimeError('Redis snapshot changed')
 def begin_loader():
  nonlocal loader
  record('publication_start');loader=subprocess.Popen(['/usr/local/bin/image-link','--result','/output/publication.json','--jit-metadata','--cgroup','/sys/fs/cgroup/redis','/switch/image.tsv','--','/usr/bin/python3.12','/redis-live.py','lease'],stdout=(OUT/'loader.stdout').open('w'),stderr=(OUT/'loader.stderr').open('w'))
  while not (OUT/'lease-ready').exists():
   if loader.poll() is not None:raise RuntimeError('loader exited before ready')
   time.sleep(.01)
  record('eligibility_ready',child_ready=float((OUT/'lease-ready').read_text()))
 def withdraw():
  record('eligibility_disable_start');cache_off();record('callbacks_drained');(OUT/'withdraw').write_text('withdraw');rc=loader.wait();record('entry_restored',returncode=rc)
  if rc:raise RuntimeError('loader returned '+str(rc))
 def switches():
  try:
   time.sleep(max(0,start+30-time.monotonic()));begin_loader();check('during');time.sleep(max(0,start+60-time.monotonic()));withdraw()
  except Exception as e:errors.append(repr(e));(OUT/'redis-transition-error.txt').write_text(traceback.format_exc())

 try:
  check('before')
  if dual:begin_loader()
  layout=json.loads(Path('/redis-observer-layout.json').read_text());observers={}
  for port in engines:
   clients[port]=subprocess.Popen(['/usr/bin/python3.12','/redis-live.py','client',str(port)],stdout=(OUT/('client-'+str(port)+'.stdout')).open('w'),stderr=(OUT/('client-'+str(port)+'.stderr')).open('w'))
  start=time.monotonic();result['client_start_monotonic']=start;(OUT/'go').write_text('go')
  for port,worker in clients.items():
   while True:
    if worker.poll() is not None:raise RuntimeError('client exited before observation')
    try:
     if Path('/proc/'+str(worker.pid)+'/comm').read_text().strip()=='redis-benchmark':break
    except (FileNotFoundError,ProcessLookupError):pass
    time.sleep(.005)
   observer=RedisHDR(worker.pid,layout);observers[port]=observer
   while observer.sample() is None:time.sleep(.005)
  if dual:
   def middle():
    try:time.sleep(max(0,start+30-time.monotonic()));check('during')
    except Exception as e:errors.append(repr(e))
   thread=threading.Thread(target=middle)
  else:thread=threading.Thread(target=switches)
  thread.start()
  with (OUT/'redis-series.jsonl').open('w')as series,(OUT/'redis-histograms.jsonl').open('w')as full:
   for second in range(1,91):
    time.sleep(max(0,start+second-time.monotonic()))
    for port,observer in observers.items():
     row=observer.sample();row.update(second=second,port=port,relative_seconds=row['monotonic']-start);full.write(json.dumps(row)+'\n');summary={k:v for k,v in row.items()if k!='delta_bins'};summary['native_get_calls']=engines[port].calls()
     if port==6379:
      try:
       states=G.socket_state();summary['live_callback_entries']=len(states);summary['live_callback_hits']=sum(x['hits']for x in states)
      except OSError:summary['live_callback_entries']=None;summary['live_callback_hits']=None
     else:summary['live_callback_entries']=0;summary['live_callback_hits']=0
     series.write(json.dumps(summary)+'\n')
    series.flush();full.flush()
    if second%5==0:G.progress('live-second '+str(second))
  time.sleep(max(0,start+91-time.monotonic()))
  for worker in clients.values():worker.send_signal(signal.SIGINT)
  result['client_stop_returncodes']={str(port):worker.wait()for port,worker in clients.items()}
  for observer in observers.values():observer.close()
  thread.join();check('after')
  if dual:withdraw()
  result['errors']=errors;result['returncode']=int(bool(errors))
 except Exception as e:result['error']=repr(e);(OUT/'redis-error.txt').write_text(traceback.format_exc())
 finally:
  for worker in clients.values():
   if worker.poll() is None:worker.send_signal(signal.SIGINT);worker.wait()
  result['shutdown']={str(port):subprocess.run(['redis-cli','-p',str(port),'shutdown','nosave'],capture_output=True,text=True).returncode for port in engines}
  drain=[]
  while True:
   running=[]
   for file in ['redis-server-pids','redis-stock-pids']:
    if not (OUT/file).exists():continue
    for pid in (OUT/file).read_text().split():
     try:
      state=Path('/proc/'+pid+'/stat').read_text().rsplit(')',1)[1].split()[0]
      if state not in ('Z','X'):running.append(int(pid))
     except (FileNotFoundError,ProcessLookupError):pass
   try:entries=len(G.socket_state())
   except OSError:entries=0
   row=dict(monotonic=time.monotonic(),running_pids=running,socket_entries=entries);drain.append(row);(OUT/'redis-drain.json').write_text(json.dumps(drain)+'\n')
   if not running and not entries:break
   time.sleep(.01)
  if loader is not None and loader.poll() is None:(OUT/'withdraw').write_text('withdraw');loader.wait()
  result['final_drain']=row;(OUT/'redis-live-result.json').write_text(json.dumps(result,indent=2)+'\n')
 if result['returncode']:raise SystemExit(1)
if __name__=='__main__':
 if MODE=='lease':lease()
 elif MODE=='client':client(int(sys.argv[2]))
 elif MODE=='seed-second':
  sys.argv=['seed','seed'];engine(6380).main()
 else:main()
