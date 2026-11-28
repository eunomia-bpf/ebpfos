"""Paired real libbpf build inside the two workspace views, one guest per pair."""
import ctypes,hashlib,importlib.util,json,os,shutil,stat,subprocess,sys,time,traceback
from pathlib import Path
import w2_bpf as B
OUT=Path('/output');CG=Path('/sys/fs/cgroup/agent-build');LOWER=Path('/tmp/w2-build-lower');VIEW=Path('/tmp/w2-build-view');WS=VIEW/'ws';BRANCH=Path('/tmp/w2-build-branches')
libc=ctypes.CDLL(None,use_errno=True);libc.mount.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_ulong,ctypes.c_char_p];libc.mount.restype=ctypes.c_int

def save(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,indent=2)+'\n')
def mount(source,target,kind=None,flags=0,options=None):
 enc=lambda x:os.fsencode(x)if x is not None else None
 if libc.mount(enc(source),enc(target),enc(kind),flags,enc(options))<0:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
def unmount(path):subprocess.run(['/bin/busybox','umount',str(path)],check=True,capture_output=True)
def join(): (CG/'cgroup.procs').write_text(str(os.getpid()))
def marker(event,condition='pair'):
 with open('/dev/console','w')as f:f.write('W2_BUILD_'+event+' '+condition+' '+str(time.monotonic_ns())+'\n')
def tree_hash(root):
 h=hashlib.sha256()
 for path in sorted(root.rglob('*')):
  mode=path.lstat().st_mode;h.update(str(path.relative_to(root)).encode()+b'\0'+str(mode).encode()+b'\0')
  if stat.S_ISLNK(mode):h.update(os.readlink(path).encode())
  elif stat.S_ISREG(mode):
   with path.open('rb')as stream:
    while True:
     block=stream.read(1048576)
     if not block:break
     h.update(block)
 return h.hexdigest()
def oracle():
 try:
  names=sorted(p.name for p in WS.iterdir());value=(WS/'view-id.txt').read_text();hidden=not(WS/'deleted.txt').exists()
  return dict(names=names,view_id=value,hidden=hidden,pass_=value=='workspace-build\n'and hidden and'deleted.txt'not in names)
 except Exception as error:return dict(pass_=False,error=repr(error))
def command(fd,op,path=None):
 target=os.open(path,os.O_PATH|os.O_DIRECTORY)if path is not None else 0
 try:
  B.command(fd,op,target);os.stat('/tmp');value=B.command(fd)
  if value:raise RuntimeError('workspace control did not complete: '+str(op))
 finally:
  if path is not None:os.close(target)

def worker(condition):
 arm=OUT/condition;join();before=oracle();(arm/'contention-start.stat').write_text(Path('/proc/stat').read_text());marker('START',condition)
 rc=1
 try:
  spec=importlib.util.spec_from_file_location('original_compilation','/compile-workload.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  def routed(value):
   value=str(value)
   return arm/value.removeprefix('/output/')if value.startswith('/output/')else Path(value)
  module.Path=routed
  rc=module.guest_build(workload='libbpf')
 except Exception:(arm/'worker-error.txt').write_text(traceback.format_exc())
 finally:
  marker('END',condition);(arm/'contention-end.stat').write_text(Path('/proc/stat').read_text())
 after=oracle();library=Path('/guestroot/build/libbpf.so');product=None
 if library.exists():
  shutil.copyfile(library,arm/'libbpf.so');product=dict(bytes=library.stat().st_size,sha256=hashlib.sha256(library.read_bytes()).hexdigest())
 save(arm/'worker.json',dict(returncode=rc,cgroup=Path('/proc/self/cgroup').read_text(),inside_before=before,inside_after=after,product=product))
 return rc

def lease(condition):
 arm=OUT/condition;branch=BRANCH/condition;bindings=[];cmd=None;overlay=False;errors=[];cleanup=[];join()
 try:
  if condition=='ebpfos':
   cmd=B.command_fd();command(cmd,1,branch);command(cmd,3,VIEW);command(cmd,4,branch)
  else:
   (branch/'deleted.txt').unlink();os.mknod(branch/'deleted.txt',stat.S_IFCHR|0o600,os.makedev(0,0));work=Path('/tmp/w2-overlay-work');work.mkdir()
   mount('overlay',WS,'overlay',options='lowerdir='+str(LOWER)+',upperdir='+str(branch)+',workdir='+str(work));overlay=True
   (arm/'mountinfo.txt').write_text(Path('/proc/self/mountinfo').read_text())
  for name,destination in [('src/kernel-tools','/guestroot/src/kernel-tools'),('build','/guestroot/build')]:
   mount(WS/name,destination,flags=4096);bindings.append(destination)
  if cmd is not None:command(cmd,4,Path('/guestroot/src/kernel-tools'))
  save(arm/'lease-ready.json',dict(monotonic_ns=time.monotonic_ns(),namespace=os.readlink('/proc/self/ns/mnt'),cgroup=Path('/proc/self/cgroup').read_text()))
  while not(arm/'withdraw').exists():time.sleep(.05)
 except Exception:
  errors.append(traceback.format_exc());(arm/'lease-error.txt').write_text(errors[-1])
 finally:
  if cmd is not None:
   try:command(cmd,5);cleanup.append('parents released')
   except Exception:errors.append(traceback.format_exc())
  for destination in reversed(bindings):
   try:unmount(destination);cleanup.append('unmounted '+destination)
   except Exception:errors.append(traceback.format_exc())
  if overlay:
   try:unmount(WS);cleanup.append('overlay unmounted')
   except Exception:errors.append(traceback.format_exc())
  if cmd is not None:
   try:command(cmd,2);cleanup.append('target released')
   except Exception:errors.append(traceback.format_exc())
   os.close(cmd)
  save(arm/'lease-result.json',dict(errors=errors,cleanup=cleanup,monotonic_ns=time.monotonic_ns()))
 return int(bool(errors))

def arm_run(condition):
 arm=OUT/condition;arm.mkdir(exist_ok=True);started=time.monotonic_ns();errors=[];holder=None;worker_rc=None
 if libc.unshare(0x00020000):raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
 mount(None,'/',flags=16384|262144)
 base=[sys.executable,__file__,'lease',condition]
 if condition=='ebpfos':base=['/usr/local/bin/image-link','--result',str(arm/'publication.json'),'--jit-metadata','--cgroup',str(CG),'/switch/image.tsv','--']+base
 try:
  with(arm/'lease.stdout').open('w')as stdout,(arm/'lease.stderr').open('w')as stderr:
   holder=subprocess.Popen(base,stdout=stdout,stderr=stderr)
   while not(arm/'lease-ready.json').exists()and holder.poll()is None:time.sleep(.05)
   if not(arm/'lease-ready.json').exists():raise RuntimeError('workspace holder exited before ready: '+str(holder.poll()))
   setup_ns=time.monotonic_ns()-started
   with(arm/'worker.stdout').open('w')as log,(arm/'worker.stderr').open('w')as error:
    worker_rc=subprocess.run([sys.executable,__file__,'work',condition],stdout=log,stderr=error).returncode
 except Exception:errors.append(traceback.format_exc())
 finally:
  (arm/'withdraw').write_text('withdraw after worker exit\n')
  if holder is not None:holder_rc=holder.wait()
  else:holder_rc=None
 save(arm/'arm-result.json',dict(condition=condition,worker_returncode=worker_rc,holder_returncode=holder_rc,errors=errors,setup_ns=locals().get('setup_ns'),total_ns=time.monotonic_ns()-started,remaining_build_cgroup_pids=(CG/'cgroup.procs').read_text().split(),namespace=os.readlink('/proc/self/ns/mnt')))
 return int(bool(errors)or worker_rc!=0 or holder_rc!=0)

def pair_run(pair):
 LOWER.mkdir();(LOWER/'src').mkdir();shutil.copytree('/guestroot/src/kernel-tools',LOWER/'src/kernel-tools',symlinks=True);(LOWER/'build').mkdir();(LOWER/'view-id.txt').write_text('workspace-build\n');(LOWER/'deleted.txt').write_text('lower-preserved\n')
 VIEW.mkdir();WS.mkdir();BRANCH.mkdir()
 for condition in ['ebpfos','overlay']:shutil.copytree(LOWER,BRANCH/condition,symlinks=True)
 before=tree_hash(LOWER);source=tree_hash(LOWER/'src/kernel-tools');order=['ebpfos','overlay']if pair%2==0 else['overlay','ebpfos'];rows=[]
 with open('/dev/console','w')as console:console.write('CASE_REALTIME_START\n')
 try:
  for condition in order:
   result=subprocess.run([sys.executable,__file__,'arm',condition]);row=dict(condition=condition,returncode=result.returncode,source_input_sha256=source,lower_before=before,lower_after=tree_hash(LOWER));rows.append(row)
   save(OUT/'workspace-build-pair.json',dict(pair=pair,order=order,rows=rows))
   pub=OUT/condition/'publication.json'
   if condition=='ebpfos'and pub.exists():
    publication=json.loads(pub.read_text())
    if publication.get('restoration_error')or publication.get('restored_entries')!=2:break
 finally:
  with open('/dev/console','w')as console:console.write('CASE_REALTIME_END\n')
 return int(len(rows)!=2 or any(x['returncode']for x in rows))

if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='pair':raise SystemExit(pair_run(int(sys.argv[2])))
 if mode=='arm':raise SystemExit(arm_run(sys.argv[2]))
 if mode=='lease':raise SystemExit(lease(sys.argv[2]))
 if mode=='work':raise SystemExit(worker(sys.argv[2]))
