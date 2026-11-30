#!/usr/bin/env python3
"""Recoverable reads in NMI, with separately booted native/typed/helper guests."""
import argparse,gzip,importlib.util,json,shutil,subprocess,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
KERNEL=ROOT/'.build/kvm-test-kernel-x86_64'
HEADERS=ROOT/'results/px3-percpu-context-exclusion-20261010-01/headers-and-build-source.tar.gz'
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-3000:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 for name in ('abi.h','body.h','read_trace.h','Makefile','probe.c','component.cpp','control.cpp','run.py'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
 spec=importlib.util.spec_from_file_location('transport',ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 try:
  source=w/'source';source.mkdir()
  with tarfile.open(HEADERS,'r:gz') as t:t.extractall(source,filter='data')
  packed(out/'header-input.json.gz',json.dumps(dict(path=str(HEADERS),revision='b809cfaaf37b')).encode())
  prepared=w/'prepared';prepared.mkdir()
  for entry in KERNEL.iterdir():
   if entry.name not in ('Makefile','source','include','.config'):(prepared/entry.name).symlink_to(entry)
  shutil.copytree(KERNEL/'include',prepared/'include',symlinks=True);shutil.copyfile(KERNEL/'.config',prepared/'.config');(prepared/'source').symlink_to(source)
  module=w/'module';module.mkdir()
  for name in ('abi.h','body.h','read_trace.h','Makefile','probe.c'):shutil.copyfile(HERE/name,module/name)
  command(out,['gcc','--version'],'native-compiler');command(out,['make','-s','-C',source,'O='+str(prepared),'M='+str(module),'-j2','modules'],'module-build')
  command(out,['objdump','-dr',module/'probe.o'],'native-disassembly')
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'control.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  type_id=int(command(out,[w/'control','--type-id',KERNEL/'vmlinux'],'timespec-type').strip())
  common=['clang++-18','-O2','-g','-target','bpf','-mcpu=v3','-fno-exceptions','-fno-rtti','-I/usr/include/x86_64-linux-gnu','-DTIMESPEC_TYPE='+str(type_id)]
  for mode,number in [('typed',0),('helper',1)]:
   command(out,[*common,'-DREAD_MODE='+str(number),'-c',HERE / 'component.cpp','-o',w/(mode+'.o')],mode+'-build')
   command(out,[*common,'-DREAD_MODE='+str(number),'-S','-emit-llvm',HERE / 'component.cpp','-o',w/(mode+'.ll')],mode+'-ir')
   command(out,['llvm-objdump-18','-dr',w/(mode+'.o')],mode+'-disassembly')
   for suffix in ('.o','.ll'):packed(out/(mode+suffix+'.gz'),(w/(mode+suffix)).read_bytes())
  command(out,['clang++-18','--version'],'bpf-compiler');command(out,['qemu-system-x86_64','--version'],'qemu')
  for name,path in [('probe.ko',module/'probe.ko'),('control',w/'control'),('image-config',KERNEL/'.config'),('image-compile.h',KERNEL/'include/generated/compile.h')]:packed(out/(name+'.gz'),path.read_bytes())
  for mode in ('native','typed','helper'):
   files={'probe.ko':module/'probe.ko','control':w/'control'}
   if mode!='native':files['component.o']=w/(mode+'.o')
   launch='/bin/busybox insmod /probe.ko > /output/insmod.log 2>&1\necho $? > /output/insmod.rc\n/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
   transport.guest(out,w,KERNEL/'arch/x86/boot/bzImage',files,launch,mode)
   if gzip.decompress((out/mode/'insmod.rc.gz').read_bytes()).strip()!=b'0' or gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' guest failed')
 finally:
  with tarfile.open(out/'artifacts.tar.gz','w:gz') as t:
   for path in (w/'typed.o',w/'typed.ll',w/'helper.o',w/'helper.ll',w/'control',w/'module/probe.ko'):
    if path.exists():t.add(path,arcname=path.name)
 print(out,flush=True)
if __name__=='__main__':main()
