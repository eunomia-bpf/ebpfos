"""Populate nginx response template and run the unchanged wrk workload."""
import hashlib,json,os,re,socket,struct,subprocess,sys,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from guest_http import response,read_response
from redis_bpf import map_open,map_update,map_lookup,bpf
SERVER='apache'if'apache'in sys.argv[3:]else'nginx'
OUT=Path('/output');WIRE=b'GET / HTTP/1.1\r\nHost: 127.0.0.1:8080\r\n\r\n'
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
def oracle(wire):return response(wire[:-2]+b'X-Native-Oracle: 1\r\n\r\n')
def compare(wire,label,fragment=False):
 attempts=[]
 for attempt in range(5):
  native=oracle(wire)
  with socket.create_connection(('127.0.0.1',8080),timeout=5) as s:
   if fragment:s.sendall(wire[:10]);time.sleep(.02);s.sendall(wire[10:])
   else:s.sendall(wire)
   with s.makefile('rb') as f:actual=read_response(f,wire.startswith(b'HEAD '))
  (OUT/(label+'-'+str(attempt)+'-native.bin')).write_bytes(native);(OUT/(label+'-'+str(attempt)+'-actual.bin')).write_bytes(actual)
  attempts.append(dict(equal=actual==native,native_sha256=hashlib.sha256(native).hexdigest(),actual_sha256=hashlib.sha256(actual).hexdigest()))
  if actual==native:return attempts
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

def main():
 candidate=sys.argv[1]=='candidate';preflight=sys.argv[2]=='preflight';classes=len(sys.argv)>3 and sys.argv[3]=='request-classes';result=dict(candidate=candidate,service=SERVER,preflight=preflight,returncode=1)
 try:
  file=Path('/tmp/nginx/html/index.html');initial=file.read_bytes();result['file_sha256_before']=hashlib.sha256(initial).hexdigest()
  raw=oracle(WIRE);(OUT/'nginx-template.bin').write_bytes(raw)
  header,body=raw.split(b'\r\n\r\n',1)
  if body!=initial or len(initial)!=4096:raise RuntimeError('native template/file mismatch')
  offset=raw.index(b'Date: ')+6
  if len(raw)>8192 or len(WIRE)>512 or raw[offset+29:offset+31]!=b'\r\n':raise RuntimeError('unexpected native template domain')
  if candidate:
   fd=map_open('uc1_http_config')
   try:map_update(fd,bytes(4),struct.pack('<4I512s8192s21s36s3x',len(WIRE),len(raw),offset,0,WIRE,raw,b'SunMonTueWedThuFriSat',b'JanFebMarAprMayJunJulAugSepOctNovDec'))
   finally:os.close(fd)
  result['request_classes']=classes
  other_wire=WIRE.replace(b'GET / ',b'GET /other.dat ',1)
  if classes:result['other_before_bytes']=compare(other_wire,'other-before')
  result['before_bytes']=compare(WIRE,'before')
  if preflight:
   with socket.create_connection(('127.0.0.1',8080),timeout=5) as s,s.makefile('rb') as f:
    s.sendall(WIRE);read_response(f)
    before=stats() if candidate else dict(hits=0,bytes=0)
    trace(True)
    for i in range(2):
     s.sendall(WIRE);data=read_response(f)
     (OUT/('fast-'+str(i)+'.bin')).write_bytes(data)
     if data.split(b'\r\n\r\n',1)[1]!=initial:raise RuntimeError('fast reply body mismatch')
    result['two_get_worker_wakeups']=trace(False)
    after=stats() if candidate else before
    result['two_get_stats_delta']={k:after[k]-before[k] for k in before}
    if candidate and result['two_get_stats_delta']['hits']!=2:raise RuntimeError('missing actual fast replies')
   forms=dict(head=WIRE.replace(b'GET ',b'HEAD ',1),query=WIRE.replace(b'GET / ',b'GET /?x=1 ',1),other_file=WIRE.replace(b'GET / ',b'GET /missing ',1),host=WIRE.replace(b'127.0.0.1:8080',b'localhost:8080'),extra=WIRE[:-2]+b'X-Test: yes\r\n\r\n',range=WIRE[:-2]+b'Range: bytes=0-15\r\n\r\n',conditional=WIRE[:-2]+b'If-None-Match: '+next(l.split(b': ',1)[1] for l in header.split(b'\r\n') if l.startswith(b'ETag: '))+b'\r\n\r\n')
   result['fallbacks']={name:compare(wire,name) for name,wire in forms.items()};result['fragment']=compare(WIRE,'fragment',True)
  else:
   before=stats() if candidate else dict(hits=0,bytes=0)
   def bench(item):
    name,url=item;command=['wrk','--latency','-t2','-c16','-d30s','http://127.0.0.1:8080/'+url]
    with (OUT/(name+'.txt')).open('w')as out,(OUT/(name+'.stderr')).open('w')as err:
     return dict(command=command,returncode=subprocess.run(command,stdout=out,stderr=err).returncode)
   if classes:
    with open('/dev/console','w')as f:f.write('CASE_REALTIME_START\n')
    start=time.monotonic()
    with ThreadPoolExecutor(max_workers=2)as pool:measured=list(pool.map(bench,[('nginx',''),('nginx-other','other.dat')]))
    result['commands']=measured;rc=next((r['returncode']for r in measured if r['returncode']),0)
    result['benchmark_seconds']=time.monotonic()-start
    with open('/dev/console','w')as f:f.write('CASE_REALTIME_END\n')
   else:
    command=['wrk','--latency','-t4','-c32','-d30s','http://127.0.0.1:8080/'];result['command']=command
    with open('/dev/console','w') as f:f.write('CASE_REALTIME_START\n')
    start=time.monotonic()
    def measure(item):
     name,port=item;cmd=['wrk','--latency','-t4','-c32','-d30s',f'http://127.0.0.1:{port}/']
     with (OUT/(name+'.txt')).open('w')as out,(OUT/(name+'.stderr')).open('w')as err:
      return dict(service=SERVER if port==8080 else'nginx-neighbour',command=cmd,returncode=subprocess.run(cmd,stdout=out,stderr=err).returncode)
    if SERVER=='apache':
     with ThreadPoolExecutor(max_workers=2)as pool:measured=list(pool.map(measure,[('nginx',8080),('nginx-peer',8081)]))
     result['commands']=measured;rc=next((r['returncode']for r in measured if r['returncode']),0)
    else:rc=measure(('nginx',8080))['returncode']
    result['benchmark_seconds']=time.monotonic()-start
    with open('/dev/console','w') as f:f.write('CASE_REALTIME_END\n')
   after=stats() if candidate else before;result['benchmark_stats_delta']={k:after[k]-before[k]for k in before}
   text=(OUT/'nginx.txt').read_text();result['requests']=int(re.search(r'(\d+) requests in',text)[1]);result['fast_path_share']=result['benchmark_stats_delta']['hits']/result['requests']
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
 if sys.argv[1]=='after-restore':after_restore()
 else:main()
