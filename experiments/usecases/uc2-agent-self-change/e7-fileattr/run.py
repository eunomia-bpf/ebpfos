"""E7 workload transport over the existing compiler, normal loader and scoped link."""
import argparse,csv,gzip,io,json,re,socket,subprocess,sys,tarfile,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.kvm_guest import guest,write_serial_artifact
from tools.componentizer.native_set.compile_original_unit import frontend_command,without_source_declaration_plugin
from runtime.native.native_entries import source_type_command
from tools.componentizer.whole_kernel.compile_source import compile_source
from tools.aot.census import prepare as prepare_census
from runtime.link.image import prepare

class JitObservation:
 """Untimed QEMU RSP observation; never consulted by admission or publication.

 Uses the upstream Z1 hardware-breakpoint packet and x86-64 RIP register 16.
 QEMU thread IDs identify virtual CPUs, not Linux processes. The guest parks
 its peer and executes one real lsattr audit per explicitly labelled phase.
 """
 def __init__(self,path,out):
  self.path=path;self.out=out;self.sock=None;self.rows=[];self.worker=None;self.done=threading.Event()
 def send(self,command):
  data=command.encode();self.sock.sendall(b'$'+data+b'#'+f'{sum(data)%256:02x}'.encode())
 def receive(self):
  while True:
   ch=self.sock.recv(1)
   if not ch:raise EOFError('QEMU debugger disconnected')
   if ch==b'$':break
  data=bytearray()
  while True:
   ch=self.sock.recv(1)
   if not ch:raise EOFError('QEMU debugger disconnected in packet')
   if ch==b'#':break
   data.extend(ch)
  self.sock.recv(2);self.sock.sendall(b'+')
  return data.decode(errors='replace')
 def request(self,command):
  self.send(command);return self.receive()
 def save(self):
  (self.out/'witness.json').write_text(json.dumps(self.rows,indent=2))
 def begin(self,fields):
  phase,participant,program,address,length,identity,controller=fields
  if self.sock is None:
   self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);self.sock.connect(str(self.path))
   initial=self.request('?');self.request('Hc-1')
  else:
   self.sock.sendall(b'\x03');initial=self.receive()
  row=dict(phase=int(phase),participant=participant,program_id=int(program),
           address=int(address,16),length=int(length),identity=identity,
           controller_pid=int(controller),initial_stop=initial,begin_host_ns=time.monotonic_ns())
  self.rows.append(row);self.row=row;self.done.clear()
  row['arm_reply']=self.request(f'Z1,{row["address"]:x},1')
  self.send('c')
  if row['arm_reply']=='OK':
   self.worker=threading.Thread(target=self.capture,args=(row,),daemon=True);self.worker.start()
  else:
   row['observation']='hardware breakpoint unavailable';self.worker=None;self.done.set()
  self.save()
 def capture(self,row):
  try:
   stop=self.receive();row['stop_packet']=stop
   match=re.search(r'thread:([^;]+)',stop)
   if match:row['gdb_thread']=match[1];row['thread_reply']=self.request('Hg'+match[1])
   # QEMU 8.2 KVM synchronizes CPU state in g, but not in p.
   row['registers_reply']=self.request('g')
   register=self.request('p10');row['rip_reply']=register
   rip=int.from_bytes(bytes.fromhex(register),'little');row['rip']=rip
   row['instruction_reply']=self.request(f'm{rip:x},10')
   row['inside_jit']=row['address']<=rip<row['address']+row['length']
   row['at_armed_address']=rip==row['address']
   row['hardware_hit']=stop.startswith(('T05','S05')) and row['at_armed_address']
  except Exception as error:
   row['observer_error']=str(error)
  finally:
   try:row['remove_reply']=self.request(f'z1,{row["address"]:x},1')
   except Exception as error:row['remove_error']=str(error)
   try:self.send('c')
   except Exception as error:row['resume_error']=str(error)
   row['stop_host_ns']=time.monotonic_ns();self.done.set()
 def end(self):
  if not self.done.is_set():self.sock.sendall(b'\x03')
  if self.worker:self.worker.join()
  self.row['guest_completed']=True;self.save()
 def close(self):
  self.sock.sendall(b'\x03');self.rows[-1]['detach_stop']=self.receive()
  try:reply=self.request('D')
  except Exception as error:reply=str(error)
  self.sock.close();self.rows[-1]['detach_reply']=reply;self.save()

p=argparse.ArgumentParser();p.add_argument('--proposal',type=Path,default=Path(__file__).with_name('proposal.c'));p.add_argument('--run',required=True);p.add_argument('--witness',action='store_true');p.add_argument('--trace',type=int,default=0);a=p.parse_args()
base=Path('/workspaces/uc2-inputs/e7-workload');work=base/a.run;work.mkdir(exist_ok=True)
out=ROOT/'results/uc2/e7-workload'/a.run;out.mkdir(parents=True,exist_ok=True)
config=json.loads(Path(__file__).with_name('config.json').read_text());target=config['target'];context=Path(config['image_inputs']);compiler=Path(config['compiler'])
commands=[];buffer=b'';row={'proposal':str(a.proposal),'function':target}
scratch=Path('/var/tmp/uc2-e7');scratch.mkdir(parents=True,exist_ok=True)
observer=JitObservation(scratch/('gdb-'+a.run),out) if a.witness else None

def run(label,argv,**kw):
 argv=list(map(str,argv));start=time.monotonic_ns();r=subprocess.run(argv,capture_output=True,text=True,**kw)
 commands.append(dict(label=label,argv=argv,rc=r.returncode,nanoseconds=time.monotonic_ns()-start,stdout=r.stdout,stderr=r.stderr))
 (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));r.check_returncode();return r.stdout

def package(source):
 d=work;begin=time.monotonic_ns();(d/'source.c').write_text(source)
 try:
  command=without_source_declaration_plugin(frontend_command(context/'build',Path(config['recipe']),d/'source.bc',source=d/'source.c'))
  command=source_type_command(command,[target],context/'source-declarations.so',d/'declarations')
  run('C-frontend',command,cwd=context/'build')
  run('extract',[compiler/'units','--input',d/'source.bc','--out',d/'extracted','--native-pointer-results','--select-function='+target])
  selected=next(r for r in csv.DictReader((d/'extracted/functions-0.tsv').open(),delimiter='\t') if r['function']==target)
  compiled=compile_source(d/'extracted'/(selected['id']+'.bc'),compiler,context/'component-aot-fixed.vmlinux',d/'compiled',cache=scratch/'source-cache')
  row['compilation']=compiled
  prepare_census(d/'compiled',context/'native.o',d/'prepared',base/'census-unit',compiler/'bpf-codegen')
  entries=json.loads((d/'prepared/entries.json').read_text())
  prepare([{**entry,'tier':'verified'} for entry in entries],d/'package');row['compiler']='compiled'
 except Exception as e:
  row.update(compiler='refused',compiler_error=str(e));(d/'package').mkdir(exist_ok=True);(d/'package/compile-error').write_text(str(e))
 row['compile_package_ns']=time.monotonic_ns()-begin
 result=io.BytesIO()
 with tarfile.open(fileobj=result,mode='w') as archive:
  for f in (d/'package').iterdir():
   if f.is_file():
    data=f.read_bytes();info=tarfile.TarInfo(f.name);info.size=len(data);info.mode=0o644;archive.addfile(info,io.BytesIO(data))
 return result.getvalue()

def serial(proc,data):
 global buffer
 buffer+=data
 while b'\n' in buffer:
  line,buffer=buffer.split(b'\n',1);line=line.strip().decode(errors='replace')
  if line.startswith('UC2_SOURCE '):
   _,ident,name,hexed=line.split(' ',3);source=bytes.fromhex(hexed).decode()
   row['received_bytes']=len(source.encode());row['received_matches_proposal']=source.encode()==a.proposal.read_bytes()
   write_serial_artifact(proc.stdin,package(source))
  elif line.startswith('UC2_VERIFY '):
   _,ident,rc=line.split();row['verifier_rc']=int(rc)
   (out/'admission.json').write_text(json.dumps(row,indent=2))
   proc.stdin.write(f'UC2_ADMIT {ident} {int(rc)==0:d}\n'.encode());proc.stdin.flush()
  elif line.startswith('UC2_WITNESS_BEGIN '):
   observer.begin(line.split()[1:]);proc.stdin.write(b'UC2_WITNESS_GO\n');proc.stdin.flush()
  elif line.startswith('UC2_WITNESS_DONE '):
   observer.end();proc.stdin.write(b'UC2_WITNESS_RELEASE\n');proc.stdin.flush()
  elif line=='UC2_WITNESS_CLOSE':
   observer.close();proc.stdin.write(b'UC2_WITNESS_CLOSED\n');proc.stdin.flush()

run('scanner-build',['clang-18','-O2','-static','-Wall','-Wextra','-Werror','-D__force=','-I'+str(ROOT),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),Path(__file__).with_name('workload.c'),ROOT/'runtime/link/kernel_rule.c',ROOT/'runtime/link/cgroup_rule.c',config['libbpf'],'-lelf','-lz','-lzstd','-o',work/'scanner'])
files={'scanner':work/'scanner','image-link':context/'image-link','image-export':context/'build/image_export','lower.img':context/'lower.img','model-proposal.c':a.proposal,'lsattr':Path('/usr/bin/lsattr')}
if a.trace:
 receipt=ROOT/config['trace_receipt']
 receipts=[receipt,*sorted(receipt.parent.glob(receipt.stem+'-[0-9][0-9][0-9].csv'))]
 names={r['function'] for path in receipts for r in csv.DictReader(path.open()) if r.get('record')=='function' and r.get('verified')=='1'}
 (work/'verified.names').write_text('\n'.join(sorted(names))+'\n')
 files['verified.names']=work/'verified.names'
 (out/'reachability.json').write_text(json.dumps(dict(receipts=list(map(str,receipts)),verified_names=len(names),application_audits=a.trace),indent=2))
for line in run('lsattr-libraries',['ldd','/usr/bin/lsattr']).splitlines():
 m=re.search(r'(/\S+)',line)
 if m:files[m[1].lstrip('/')]=Path(m[1])
launch=f"""exec 2>/output/controller.stderr
set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /data /sys/fs/cgroup
/bin/busybox losetup /dev/loop0 /lower.img
/bin/busybox mount -t ext4 /dev/loop0 /data
/bin/busybox uname -a > /output/uname
/bin/busybox cat /proc/kallsyms > /output/kallsyms
set +e
E7_TARGET={target} {'E7_WITNESS=1 ' if a.witness else ''}/scanner {'--trace '+str(a.trace) if a.trace else ''} > /output/controller.stdout
rc=$?
echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
exit "$rc"
"""
(out/'launch.sh').write_text(launch);print(run('memory-before-guest',['free','-g']),flush=True)
extra=('-cpu','host,pcid=off,la57=off')
if observer:extra+=('-gdb','unix:'+str(observer.path)+',server=on,wait=off')
guest(scratch/a.run,out,context/'component-aot-fixed.bzImage',files,launch,'guest',memory_mib=2048,retire_staging=True,on_serial=serial,extra_qemu_args=extra,kernel_args='pti=off')
print('E7_TRACE_FINISHED' if a.trace else 'E7_FINISHED',json.dumps(row),flush=True)
