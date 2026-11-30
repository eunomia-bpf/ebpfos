#!/usr/bin/env python3
"""Three actual Linux definitions, focused caller changes and separate KVM oracle."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,os,resource,shlex,shutil,subprocess,tarfile
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
IMAGE=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
NATIVE=ROOT/'.build/kvm-test-kernel-x86_64'
SELECTED=[('3120','ptrace_may_access'),('4530','cputime_adjust'),('4774','swake_up_one')]
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--build-only',action='store_true');p.add_argument('--guest-only',action='store_true');a=p.parse_args()
 out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 def command(label,args,**kw):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,**kw);packed(out/(label+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-2500:])
  return r.stdout
 if not a.guest_only:
  u=ROOT/'results/u-static-native-storage-20261014';prefixes=json.load(gzip.open(u/'prefixes.json.gz','rt'))
  with tarfile.open(u/'execution-artifacts.tar.gz') as archive:
   for name in ('strip','driver-final-corrected'):
    (w/name).write_bytes(archive.extractfile(name).read());(w/name).chmod(0o755);packed(out/(name+'.gz'),(w/name).read_bytes())
   for id,name in SELECTED:
    (w/(id+'.fields')).write_bytes(archive.extractfile(id+'/before.fields').read());packed(out/(id+'.fields.gz'),(w/(id+'.fields')).read_bytes())
  for path in HERE.iterdir():
   if path.is_file():packed(out/'sources'/(path.name+'.gz'),path.read_bytes())
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],text=True))
  lib=IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
  command('shape-build',['clang++-18','-O2',*flags,'-std=c++17','-I',ROOT,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'shape.cpp',lib,'-lelf','-lz','-lzstd','-o',w/'shape'])
  env={**os.environ,'EBPFOS_TYPE_BTF':str(IMAGE/'vmlinux')}
  for id,name in SELECTED:
   blob=prefixes[id]['blob'];data=gzip.decompress((ROOT/'results/wk-cache/blobs'/blob[:2]/(blob+'.gz')).read_bytes());assert hashlib.sha256(data).hexdigest()==blob
   (w/(id+'-cached.bc')).write_bytes(data)
   command(id+'-strip',[w/'strip',w/(id+'-cached.bc'),w/(id+'-source.bc')]);(w/(id+'-cached.bc')).unlink()
   command(id+'-driver',[w/'driver-final-corrected','--input',w/(id+'-source.bc'),'--entry',name,'--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',w/(id+'-driver.bc')],env=env)
   packed(out/(id+'-source.bc.gz'),(w/(id+'-source.bc')).read_bytes())
   for arm in ('map','typed'):
    command(id+'-'+arm+'-shape',[w/'shape',w/(id+'-driver.bc'),IMAGE/'vmlinux',name,arm,w/(id+'-'+arm+'.bc')])
    command(id+'-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(id+'-'+arm+'.bc'),'-o',w/(id+'-'+arm+'.o')])
    for suffix in ('.bc','.o'):packed(out/(id+'-'+arm+suffix+'.gz'),(w/(id+'-'+arm+suffix)).read_bytes())
   print('built',name,flush=True)
  for name in ('field_authority','field_authority_load'):
   command(name+'-build',['clang-18','-O2','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi','-c',ROOT/('tools/componentizer/idioms/'+name+'.c'),'-o',w/(name+'.o')])
  command('control-build',['clang++-18','-O2','-static','-I',ROOT,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi',HERE/'control.cpp',w/'field_authority.o',w/'field_authority_load.o',lib,'-lelf','-lz','-lzstd','-o',w/'control'])
  module=w/'module';module.mkdir(exist_ok=True);shutil.copyfile(HERE/'native.c',module/'oracle.c');(module/'Makefile').write_text('obj-m += oracle.o\nccflags-y += -I/workspaces/repository/kernel -Wno-unused-function -Wno-unused-variable\n')
  command('native-build',['make','-C',ROOT/'kernel','O='+str(NATIVE),'M='+str(module),'modules','-j2'])
  packed(out/'control.gz',(w/'control').read_bytes());packed(out/'oracle.ko.gz',(module/'oracle.ko').read_bytes())
  packed(out/'context.json.gz',json.dumps(dict(selected=SELECTED,prefixes={id:prefixes[id] for id,_ in SELECTED},image=str(IMAGE),image_sha256=hashlib.sha256((IMAGE/'arch/x86/boot/bzImage').read_bytes()).hexdigest(),native_image=str(NATIVE),native_sha256=hashlib.sha256((NATIVE/'arch/x86/boot/bzImage').read_bytes()).hexdigest(),limits='unchanged',new_operations=0)).encode())
 if a.build_only:return
 path=HERE / '../../loops/keyboard-selective-loop-cut/transport.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
 files={'control':w/'control'};commands=[]
 for id,name in SELECTED:
  files[id+'.fields']=w/(id+'.fields')
  for arm in ('map','typed'):
   label=name+'-'+arm;files[id+'-'+arm+'.o']=w/(id+'-'+arm+'.o')
   commands+=['/control /'+id+'-'+arm+'.o /'+id+'.fields '+('reject' if arm=='map' else 'execute')+' '+label+' > /output/'+label+'.csv 2> /output/'+label+'.log','echo $? > /output/'+label+'.rc']
 t.guest(out,w,IMAGE/'arch/x86/boot/bzImage',files,'\n'.join(commands),'compiled')
 commands=[]
 for key,symbol in [('ptrace','ptrace_may_access'),('cputime','cputime_adjust'),('swake','swake_up_one'),('usage','rcu_state')]:
  commands.append(key+"_address=$(/bin/busybox awk '$3==\""+symbol+"\"{print \"0x\"$1}' /proc/kallsyms)")
 commands+=['/bin/busybox insmod /oracle.ko ptrace_address="$ptrace_address" cputime_address="$cputime_address" swake_address="$swake_address" usage_address="$usage_address" > /output/module.log 2>&1','echo $? > /output/module.rc','/bin/busybox dmesg > /output/records']
 t.guest(out,w,NATIVE/'arch/x86/boot/bzImage',{'oracle.ko':w/'module/oracle.ko'},'\n'.join(commands),'native')
 print('both guests completed; inspect verdicts before claiming execution',flush=True)
if __name__=='__main__':main()
