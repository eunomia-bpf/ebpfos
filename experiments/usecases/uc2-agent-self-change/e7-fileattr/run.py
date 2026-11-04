"""E7 workload transport over the existing compiler, normal loader and scoped link."""
import argparse,csv,gzip,io,json,re,subprocess,sys,tarfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from tools.kvm_guest import guest,write_serial_artifact
from tools.componentizer.native_set.compile_original_unit import frontend_command,without_source_declaration_plugin
from runtime.native.native_entries import source_type_command
from tools.componentizer.whole_kernel.compile_source import compile_source
from tools.aot.census import prepare as prepare_census
from runtime.link.image import prepare
p=argparse.ArgumentParser();p.add_argument('--proposal',type=Path,default=Path(__file__).with_name('proposal.c'));p.add_argument('--run',required=True);a=p.parse_args()
base=Path('/workspaces/uc2-inputs/e7-workload');work=base/a.run;work.mkdir(exist_ok=True)
out=ROOT/'results/uc2/e7-workload'/a.run;out.mkdir(parents=True,exist_ok=True)
config=json.loads(Path(__file__).with_name('config.json').read_text());target=config['target'];context=Path(config['image_inputs']);compiler=Path(config['compiler'])
commands=[];buffer=b'';row={'proposal':str(a.proposal),'function':target}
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
  compiled=compile_source(d/'extracted'/(selected['id']+'.bc'),compiler,context/'component-aot-fixed.vmlinux',d/'compiled',cache=Path('/var/tmp/uc2-e7/source-cache'))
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
   row['received_bytes']=len(source.encode());row['received_matches_model']=source.encode()==a.proposal.read_bytes()
   write_serial_artifact(proc.stdin,package(source))
  elif line.startswith('UC2_VERIFY '):
   _,ident,rc=line.split();row['verifier_rc']=int(rc)
   (out/'admission.json').write_text(json.dumps(row,indent=2))
   proc.stdin.write(f'UC2_ADMIT {ident} {int(rc)==0:d}\n'.encode());proc.stdin.flush()
run('scanner-build',['clang-18','-O2','-static','-Wall','-Wextra','-Werror','-D__force=','-I'+str(ROOT),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),Path(__file__).with_name('workload.c'),ROOT/'runtime/link/kernel_rule.c',ROOT/'runtime/link/cgroup_rule.c',config['libbpf'],'-lelf','-lz','-lzstd','-o',work/'scanner'])
run('trace-build',['clang-18','-target','bpf','-O2','-g','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I/usr/include/x86_64-linux-gnu','-c',Path(__file__).with_name('trace.bpf.c'),'-o',work/'trace.o'])
files={'trace.o':work/'trace.o','scanner':work/'scanner','image-link':context/'image-link','image-export':context/'build/image_export','lower.img':context/'lower.img','model-proposal.c':a.proposal,'lsattr':Path('/usr/bin/lsattr')}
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
E7_TARGET={target} /scanner > /output/controller.stdout
rc=$?
echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
exit "$rc"
"""
(out/'launch.sh').write_text(launch);print(run('memory-before-guest',['free','-g']),flush=True)
guest(Path('/var/tmp/uc2-e7')/a.run,out,context/'component-aot-fixed.bzImage',files,launch,'guest',memory_mib=2048,retire_staging=True,on_serial=serial,extra_qemu_args=('-cpu','host,pcid=off,la57=off'),kernel_args='pti=off')
print('E7_FINISHED',json.dumps(row),flush=True)
