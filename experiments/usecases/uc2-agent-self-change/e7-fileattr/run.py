"""E7 workload transport over the existing compiler, normal loader and scoped link."""
import argparse,csv,gzip,io,json,re,subprocess,sys,tarfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.kvm_guest import guest,write_serial_artifact
from tools.kvm_guest.observation import JitObservation
from runtime.link.source_proposal import prepare as compile_proposal
from tools.aot.outputs import write_if_changed
from runtime.link.image import prepare


p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');p.add_argument('--proposal',type=Path,default=Path(__file__).with_name('proposal.c'));p.add_argument('--run',required=True);p.add_argument('--witness',action='store_true');p.add_argument('--trace',type=int,default=0);p.add_argument('--target');p.add_argument('--recipe');a=p.parse_args()
tree=a.tree.resolve();work=tree/'inputs/usecases/e7';work.mkdir(parents=True,exist_ok=True)
out=tree/'raw/e7'/a.run;out.mkdir(parents=True,exist_ok=True)
config=json.loads(Path(__file__).with_name('config.json').read_text());target=a.target or config['target'];config['recipe']=a.recipe or config['recipe'];context=tree/'inputs'
commands=[];buffer=b'';row={'proposal':str(a.proposal),'function':target}
scratch=tree/'raw/e7/staging';scratch.mkdir(parents=True,exist_ok=True)
observer=JitObservation(scratch/('gdb-'+a.run),out) if a.witness else None

def run(label,argv,**kw):
 argv=list(map(str,argv));start=time.monotonic_ns();r=subprocess.run(argv,capture_output=True,text=True,**kw)
 commands.append(dict(label=label,argv=argv,rc=r.returncode,nanoseconds=time.monotonic_ns()-start,stdout=r.stdout,stderr=r.stderr))
 (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));r.check_returncode();return r.stdout

def package(source):
 d=work;begin=time.monotonic_ns();write_if_changed(d/'source.c',source)
 try:
  entries=compile_proposal(tree,Path(config['recipe']),[target],d,source=d/'source.c',original=True)
  row['compilation']=json.loads((d/'compiled/compilation.json').read_text())
  prepare([{**entry,'tier':'verified'} for entry in entries],d/'package');row['compiler']='compiled' if entries else 'not_emitted'
 except Exception as e:
  row.update(compiler='refused',compiler_error=str(e));(d/'package').mkdir(exist_ok=True);(d/'package/compile-error').write_text(str(e))
 row['compile_package_ns']=time.monotonic_ns()-begin
 result=io.BytesIO()
 with tarfile.open(fileobj=result,mode='w') as archive:
  for f in (d/'package').iterdir():
   if f.is_file() and (f.name!='compile-error' or row['compiler']!='compiled'):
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

run('scanner-build',['make','-f',ROOT/'runtime/measure/Makefile','T='+str(tree),'e7-assets'])
assets=tree/'inputs/workloads/e7'
if a.prepare_only:
 package(a.proposal.read_text())
 row.update(counts=json.loads((context/'counts.json').read_text()),
            export_receipt=json.loads((context/'export/receipt.json').read_text()),
            producer_state=json.loads((tree/'raw/source-state.json').read_text()),
            scope='Prepared userspace scanner, ext4 fixture and proposed C package only; no guest admission or scoped execution.')
 (out/'preparation.json').write_text(json.dumps(row,indent=2))
 print('E7_PREPARED',json.dumps(row),flush=True)
 sys.exit(0 if row['compiler']=='compiled' else 1)
# The loader must come from THIS checkout. The tree keeps a real (not symlinked)
# copy under toolchain/, and on 2026-11-15 that copy was four days old and could
# not even be rebuilt: its CMake cache points at a `pipeline/kernel` path that no
# longer exists. `tools.toolchain.path` is the supported way to get the built
# binary, and it rebuilds from the current source when the sources moved.
from tools.toolchain import path as tool_path
files={'scanner':assets/'scanner','image-link':tool_path('image-link'),
       'image-export':context/'exporter/image_export','lower.img':assets/'lower.img',
       'model-proposal.c':a.proposal,'lsattr':Path('/usr/bin/lsattr')}
if a.trace:
 receipt=context/'tiers.csv'
 names={r['function'] for r in csv.DictReader(receipt.open()) if r.get('tier')=='verified'}
 write_if_changed(work/'verified.names',chr(10).join(sorted(names))+chr(10))
 files['verified.names']=work/'verified.names'
 (out/'reachability.json').write_text(json.dumps(dict(receipts=[str(receipt)],verified_names=len(names),application_audits=a.trace),indent=2))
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
subprocess.run(['bash','-n'],input=launch,text=True,check=True)
(out/'launch.sh').write_text(launch);print(run('memory-before-guest',['free','-g']),flush=True)
extra=()
if observer:extra+=('-gdb','unix:'+str(observer.path)+',server=on,wait=off')
guest(scratch/a.run,out,context/'aot.bzImage',files,launch,'guest',memory_mib=2048,retire_staging=True,on_serial=serial,extra_qemu_args=extra,kernel_args='pti=off')
print('E7_TRACE_FINISHED' if a.trace else 'E7_FINISHED',json.dumps(row),flush=True)
