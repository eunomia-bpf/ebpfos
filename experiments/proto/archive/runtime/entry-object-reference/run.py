#!/usr/bin/env python3
"""Measure object references across entry closure and publication under KVM."""
import argparse,gzip,importlib.util,json,shutil,subprocess,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
KERNEL=ROOT/'.build/kvm-test-kernel-x86_64'
HEADERS=ROOT/'results/proto-active-helper-rebind-20261011-03/headers-and-build-source.tar.gz'
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-3000:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--headers',type=Path,default=HEADERS);a=p.parse_args()
 out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 for name in ('abi.h','body.h','step.h','object.h','bad-ref.c','publication_trace.h','Makefile','probe.c','component.c','replacement.c','control.cpp','run.py'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 try:
  source=w/'source';source.mkdir()
  with tarfile.open(a.headers,'r:gz') as t:t.extractall(source,filter='data')
  packed(out/'header-input.json.gz',json.dumps(dict(path=str(a.headers),revision='b809cfaaf37b')).encode())
  prepared=w/'prepared';prepared.mkdir()
  for entry in KERNEL.iterdir():
   if entry.name not in ('Makefile','source','include','.config'):(prepared/entry.name).symlink_to(entry)
  shutil.copytree(KERNEL/'include',prepared/'include',symlinks=True);shutil.copyfile(KERNEL/'.config',prepared/'.config');(prepared/'source').symlink_to(source)
  module=w/'module';module.mkdir()
  for name in ('abi.h','body.h','step.h','publication_trace.h','Makefile','probe.c'):shutil.copyfile(HERE/name,module/name)
  command(out,['gcc','--version'],'native-compiler');command(out,['make','-s','-C',source,'O='+str(prepared),'M='+str(module),'-j2','modules'],'module-build')
  command(out,['objdump','-dr',module/'probe.o'],'native-disassembly')
  common=['clang-18','-O2','-g','-target','bpf','-mcpu=v3','-I/usr/include/x86_64-linux-gnu']
  command(out,[*common,'-c',HERE / 'bad-ref.c','-o',w/'bad-ref.o'],'bad-ref-build')
  command(out,[*common,'-DEARLY_ACQUIRE','-c',HERE / 'component.c','-o',w/'component.o'],'component-build')
  command(out,[*common,'-DEARLY_ACQUIRE','-S','-emit-llvm',HERE / 'component.c','-o',w/'component.ll'],'component-ir')
  command(out,['llvm-objdump-18','-dr',w/'component.o'],'component-disassembly')
  command(out,[*common,'-DLATE_ACQUIRE','-c',HERE / 'component.c','-o',w/'late-component.o'],'late-component-build')
  command(out,[*common,'-DLATE_ACQUIRE','-S','-emit-llvm',HERE / 'component.c','-o',w/'late-component.ll'],'late-component-ir')
  command(out,['llvm-objdump-18','-dr',w/'late-component.o'],'late-component-disassembly')
  for name,defines in [('candidate-a',[]),('candidate-b',['-DHELPER_B'])]:
   command(out,[*common,*defines,'-c',HERE / 'replacement.c','-o',w/(name+'.o')],name+'-build')
   command(out,[*common,*defines,'-S','-emit-llvm',HERE / 'replacement.c','-o',w/(name+'.ll')],name+'-ir')
   command(out,['llvm-objdump-18','-dr',w/(name+'.o')],name+'-disassembly')
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-pthread','-o',w/'control'],'control-build')
  command(out,['clang++-18','--version'],'bpf-compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  for name,path in [('probe.ko',module/'probe.ko'),('component.o',w/'component.o'),('late-component.o',w/'late-component.o'),('late-component.ll',w/'late-component.ll'),('bad-ref.o',w/'bad-ref.o'),('component.ll',w/'component.ll'),*[(name+suffix,w/(name+suffix)) for name in ('candidate-a','candidate-b') for suffix in ('.o','.ll')],('control',w/'control'),('image-config',KERNEL/'.config'),('image-compile.h',KERNEL/'include/generated/compile.h')]:packed(out/(name+'.gz'),path.read_bytes())
  failed=[]
  for mode in ('native','compiled'):
   files={'probe.ko':module/'probe.ko','control':w/'control'}
   if mode=='compiled':files.update({'component.o':w/'component.o','late-component.o':w/'late-component.o','bad-ref.o':w/'bad-ref.o',**{name+'.o':w/(name+'.o') for name in ('candidate-a','candidate-b')}})
   launch='echo 0 > /proc/sys/debug/kprobes-optimization\n/bin/busybox cat /proc/sys/debug/kprobes-optimization > /output/kprobes-optimization\n/bin/busybox insmod /probe.ko > /output/insmod.log 2>&1\necho $? > /output/insmod.rc\n/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
   transport.guest(out,w,KERNEL/'arch/x86/boot/bzImage',files,launch,mode)
   if gzip.decompress((out/mode/'insmod.rc.gz').read_bytes()).strip()!=b'0' or gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':failed.append(mode)
  if failed:raise RuntimeError(','.join(failed)+' guest failed')
 except Exception:
  import traceback
  packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:
  with tarfile.open(out/'artifacts.tar.gz','w:gz') as t:
   for path in (w/'component.o',w/'late-component.o',w/'late-component.ll',w/'bad-ref.o',w/'component.ll',*[w/(name+suffix) for name in ('candidate-a','candidate-b') for suffix in ('.o','.ll')],w/'control',w/'module/probe.ko'):
    if path.exists():t.add(path,arcname=path.name)
 print(out,flush=True)
if __name__=='__main__':main()
