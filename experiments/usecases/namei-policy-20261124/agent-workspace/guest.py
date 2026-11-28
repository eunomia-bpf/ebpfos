"""Same-process view and target-epoch oracles, without a performance verdict."""
import ctypes,json,os,struct,threading,traceback,subprocess,sys
from pathlib import Path
OUT=Path('/output'); ROOT=Path('/tmp/agent-w2'); CG=Path('/sys/fs/cgroup/agents')
libc=ctypes.CDLL(None,use_errno=True);libc.syscall.restype=ctypes.c_long

def bpf(cmd,data):
 b=ctypes.create_string_buffer(data);r=libc.syscall(321,cmd,ctypes.byref(b),len(data))
 if r<0:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
 return r

def command_fd():
 s=ctypes.create_string_buffer(b'/sys/fs/bpf/uc_aw_command');return bpf(7,struct.pack('QII',ctypes.addressof(s),0,0))

def command(fd,value=None,target_fd=0):
 k=ctypes.create_string_buffer(struct.pack('I',0));v=ctypes.create_string_buffer(struct.pack('II',value or 0,target_fd))
 bpf(1 if value is None else 2,struct.pack('IIQQQ',fd,0,ctypes.addressof(k),ctypes.addressof(v),0));return struct.unpack_from('II',v)[0]

def move(name):
 (CG/name/'cgroup.threads').write_text(str(threading.get_native_id()))

def setup():
 (CG/'cgroup.procs').write_text(str(os.getpid()))
 move('stock')
 for name,text in [('ws','native'),('base/awbranch','base'),('upper/awbranch','upper')]:
  p=ROOT/name;p.mkdir(parents=True,exist_ok=True)
  (p/'main.txt').write_text(text);(p/'deleted.txt').write_text('present')
  (p/'src').mkdir(exist_ok=True);(p/'src/hdr.h').write_text(text+' header')
  os.stat(p);os.stat(p/'main.txt')
 (CG/'cgroup.procs').write_text(str(os.getpid()))
 move('stock')

def observe():
 p=ROOT/'ws';names=sorted(x.name for x in p.iterdir())
 try:(p/'deleted.txt').stat();hidden=False
 except FileNotFoundError:hidden=True
 return dict(main=(p/'main.txt').read_text(),header=(p/'src/hdr.h').read_text(),hidden=hidden,names=names)

def main():
 setup();fd=command_fd();rows=[];errors=[]
 try:
  for epoch in ['base','upper']:
   target_fd=os.open(ROOT/epoch/'awbranch',os.O_PATH|os.O_DIRECTORY)
   move('view');command(fd,1,target_fd);os.stat(ROOT/'ws');captured=command(fd)==0;move('stock');os.close(target_fd)
   rows.append(dict(epoch=epoch,operation='capture',pass_=captured))
   gate=threading.Barrier(2)
   def worker(scope):
    try:
     move(scope)
     for i in range(32):
      gate.wait();o=observe();want=epoch if scope=='view' else 'native'
      ok=o['main']==want and o['header']==want+' header' and o['hidden']==(scope=='view') and ('deleted.txt' in o['names'])==(scope=='stock')
      rows.append(dict(epoch=epoch,iteration=i,tid=threading.get_native_id(),pid=os.getpid(),scope=scope,operation='stat/open/readdir',observed=o,pass_=ok))
    except BaseException:
     errors.append(traceback.format_exc());gate.abort()
   if len(sys.argv)>1 and sys.argv[1]=='process':
    children=[subprocess.Popen([sys.executable,__file__,'worker',n,epoch],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)for n in ['view','stock']]
    for child in children:
     stdout,stderr=child.communicate()
     if child.returncode:errors.append(dict(pid=child.pid,returncode=child.returncode,stderr=stderr))
     else:rows.extend(json.loads(stdout))
   else:
    ts=[threading.Thread(target=worker,args=(n,))for n in ['view','stock']]
    for t in ts:t.start()
    for t in ts:t.join()

 finally:
  move('view');command(fd,2);os.stat(ROOT/'upper/awbranch');released=command(fd)==0;move('stock');os.close(fd)
  rows.append(dict(operation='target_release',pass_=released))
 (OUT/'filesystem-support.txt').write_text(Path('/proc/filesystems').read_text())
 (OUT/'agent-workspace-oracles.json').write_text(json.dumps(dict(rows=rows,errors=errors,failures=sum(not x['pass_']for x in rows),same_process=not(len(sys.argv)>1 and sys.argv[1]=='process'),performance_verdict=None),indent=2)+'\n')
 return int(bool(errors)or any(not x['pass_']for x in rows))
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='worker':
  scope,epoch=sys.argv[2:];move(scope);rows=[]
  for i in range(32):
   o=observe();want=epoch if scope=='view' else 'native'
   ok=o['main']==want and o['header']==want+' header' and o['hidden']==(scope=='view') and ('deleted.txt' in o['names'])==(scope=='stock')
   rows.append(dict(epoch=epoch,iteration=i,pid=os.getpid(),tid=threading.get_native_id(),scope=scope,operation='stat/open/readdir',observed=o,pass_=ok))
  print(json.dumps(rows));raise SystemExit(0)
 raise SystemExit(main())
