"""Run unchanged Redis GET/SET and observe a stock peer outside its scope."""
import errno,json,os,socket,subprocess,sys,time,threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.request import urlopen
OUT=Path('/output');BODY=b'unchanged-stock-peer\x00'+bytes(range(256))
KEY=bytes(range(16));VALUE=bytes(range(256))
COMMAND=['redis-benchmark','-h','127.0.0.1','-p','6379','--threads','4','--seed','42','-t','set,get','-n','1000000','-c','32','-r','100000','-d','256','--csv']
def save(name,obj):(OUT/name).write_text(json.dumps(obj,indent=2)+'\n')
def progress(s):
 with open('/dev/console','w')as f:f.write(s+'\n')
def request(*args):return b'*'+str(len(args)).encode()+b'\r\n'+b''.join(b'$'+str(len(a)).encode()+b'\r\n'+a+b'\r\n' for a in args)
def response(f):
 l=f.readline()
 if not l:raise RuntimeError('Redis closed')
 if l[:1]==b'$':
  n=int(l[1:-2]);v=f.read(n+2) if n>=0 else b''
  if n>=0 and (len(v)!=n+2 or v[-2:]!=b'\r\n'):raise RuntimeError('short bulk')
  return v[:-2] if n>=0 else None
 return l[1:-2]
def command(*args):
 with socket.create_connection(('127.0.0.1',6379),timeout=5)as s:
  s.sendall(request(*args))
  with s.makefile('rb')as f:return response(f)
def identity(pid=None):
 pid=pid or os.getpid();return dict(pid=pid,cgroup=Path('/proc/'+str(pid)+'/cgroup').read_text())
def peer():
 class Handler(BaseHTTPRequestHandler):
  def do_GET(self):
   self.send_response(200);self.send_header('Content-Length',str(len(BODY)));self.end_headers();self.wfile.write(BODY)
  def log_message(self,*args):pass
 server=ThreadingHTTPServer(('127.0.0.1',8080),Handler)
 save('peer-server.json',identity());(OUT/'peer-ready').touch();server.serve_forever()
def peer_client():
 phases={};r=dict(identity=identity(),scope='outside Redis cgroup;stock syscall selection',phases=phases)
 while not (OUT/'peer-stop').exists():
  phase=(OUT/'phase').read_text().strip() if (OUT/'phase').exists() else 'before'
  a=phases.setdefault(phase,dict(requests=0,errors=0,byte_mismatches=0));a['requests']+=1
  try:
   with urlopen('http://127.0.0.1:8080/',timeout=2)as f:
    if f.read()!=BODY:a['byte_mismatches']+=1
  except Exception as e:a['errors']+=1;a['last_error']=repr(e)
  save('peer-traffic.json',r);time.sleep(.25)
 save('peer-traffic.json',r)
def probe():
 r=dict(identity=identity());fd=os.open('/tmp/shortcut-fd',os.O_CREAT|os.O_TRUNC|os.O_RDWR,0o600)
 try:
  os.write(fd,VALUE);os.lseek(fd,0,os.SEEK_SET);r['regular_file']=os.read(fd,256)==VALUE
 finally:os.close(fd)
 a,b=os.pipe()
 try:os.write(b,VALUE);r['pipe']=os.read(a,256)==VALUE
 finally:os.close(a);os.close(b)
 try:os.read(-1,1);r['bad_fd']=False
 except OSError as e:r['bad_fd']=e.errno==errno.EBADF
 with socket.create_connection(('127.0.0.1',6379),timeout=5)as s:
  s.setblocking(False);r['zero_socket_read']=os.read(s.fileno(),0)==b''
  try:os.read(s.fileno(),1);r['nonblocking_empty']=False
  except OSError as e:r['nonblocking_empty']=e.errno in (errno.EAGAIN,errno.EWOULDBLOCK)
  s.setblocking(True);wire=request(b'GET',KEY);sent=0
  while sent<len(wire):sent+=os.write(s.fileno(),wire[sent:])
  reply=b''
  while len(reply)<264:
   part=os.read(s.fileno(),264-len(reply))
   if not part:raise RuntimeError('short TCP reply')
   reply+=part
  r['tcp_read_write']=reply==b'$256\r\n'+VALUE+b'\r\n'
 save('fd-probe.json',r)
 if not all(v for k,v in r.items() if k!='identity'):raise RuntimeError('fd semantics observation failed')
def snapshot():
 import hashlib,struct
 from concurrent.futures import ThreadPoolExecutor
 def shard(part):
  values={}
  with socket.create_connection(('127.0.0.1',6379),timeout=10)as s:
   with s.makefile('rb')as f:
    for start in range(part,100000,1024):
     keys=[('key:%012d'%i).encode() for i in range(start,min(start+1024,100000),4)]
     s.sendall(b''.join(request(b'GET',k) for k in keys))
     for k in keys:values[k]=response(f)
  return values
 with ThreadPoolExecutor(max_workers=4)as pool:parts=list(pool.map(shard,range(4)))
 values={k:v for p in parts for k,v in p.items()};h=hashlib.sha256()
 for k,v in sorted(values.items()):h.update(k+struct.pack('i',len(v)if v is not None else -1)+(v or b''))
 expected=(OUT/'expected-value').read_bytes()
 return dict(entries=len(values),digest=h.hexdigest(),missing=sum(v is None for v in values.values()),value_mismatches=sum(v is not None and v!=expected for v in values.values()),binary_intact=command(b'GET',KEY)==VALUE)
def seed():
 if command(b'SET',KEY,VALUE)!=b'OK':raise RuntimeError('seed failed')
 for i in range(100000):
  v=command(b'GET',('key:%012d'%i).encode())
  if v is not None:(OUT/'expected-value').write_bytes(v);return
 raise RuntimeError('warm workload has no Redis values')
def run():
 result=dict(command=COMMAND,identity=identity(),returncode=1)
 try:
  (OUT/'phase').write_text('live')
  subprocess.run(['/bin/busybox','sh','-c','echo 0 > /sys/fs/cgroup/redis/cgroup.procs; exec /usr/bin/python3.12 /guest-shortcut.py probe'],check=True)
  result['before_binary_intact']=command(b'GET',KEY)==VALUE
  progress('CASE_REALTIME_START');start=time.monotonic()
  with (OUT/'redis.csv').open('w')as out,(OUT/'redis.stderr').open('w')as err:
   p=subprocess.Popen(COMMAND,stdout=out,stderr=err)
   while p.poll()is None:
    try:p.wait(timeout=5)
    except subprocess.TimeoutExpired:progress('REDIS_SHORTCUT benchmark-running')
  result['benchmark_seconds']=time.monotonic()-start;progress('CASE_REALTIME_END')
  result['benchmark_returncode']=p.returncode;result['snapshot']=snapshot()
  if p.returncode or not result['before_binary_intact'] or result['snapshot']['value_mismatches'] or not result['snapshot']['binary_intact']:raise RuntimeError('Redis benchmark or integrity failed')
  result['returncode']=0
 finally:save('shortcut-result.json',result)
def post():
 (OUT/'phase').write_text('after-withdraw');r=snapshot();save('after-withdraw.json',r)
 before=json.loads((OUT/'shortcut-result.json').read_text())['snapshot']
 if r!=before:raise RuntimeError('Redis data changed across withdrawal')
 time.sleep(.75)
mode=sys.argv[1]
if mode=='peer':peer()
elif mode=='peer-client':peer_client()
elif mode=='probe':probe()
elif mode=='seed':seed()
elif mode=='post':post()
else:run()
