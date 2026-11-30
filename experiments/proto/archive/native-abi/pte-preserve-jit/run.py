#!/usr/bin/env python3
"""One real typed PTE store, separate native and compiled KVM guests."""
import argparse,gzip,importlib.util,json,subprocess,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
IMAGE=ROOT/'.build/wk-typed-store-a79e8e343/image/arch/x86/boot/bzImage'
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def command(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
 p.add_argument('--native-raw',type=Path,help='Reuse the completed native half of this same prototype');a=p.parse_args()
 out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 packed(out/'image-config.gz',(IMAGE.parents[3]/'.config').read_bytes())
 for name in ('abi.h','component.cpp','control.cpp','run.py'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
 spec=importlib.util.spec_from_file_location('transport',ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 try:
  command(out,['clang++-18','--version'],'compiler')
  command(out,['qemu-system-x86_64','--version'],'qemu')
  command(out,['clang++-18','-O2','-g','-target','bpf','-mcpu=v3','-fno-exceptions','-fno-rtti','-c',HERE / 'component.cpp','-o',w/'component.o'],'component-build')
  command(out,['llvm-objdump-18','-dr',w/'component.o'],'component-disassembly')
  command(out,['clang++-18','-O2','-g','-target','bpf','-mcpu=v3','-fno-exceptions','-fno-rtti','-S','-emit-llvm',HERE / 'component.cpp','-o',w/'component.ll'],'component-ir')
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/include/uapi',HERE / 'control.cpp',ROOT/'.build/u-gs-field-updates/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control'],'control-build')
  for name in ('component.o','component.ll','control'):packed(out/(name+'.gz'),(w/name).read_bytes())
  if a.native_raw:
   if gzip.decompress((a.native_raw/'native/control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('prior native guest failed')
   packed(out/'native-input.json.gz',json.dumps(dict(path=str(a.native_raw.resolve()))).encode())
  else:
   transport.guest(out,w,IMAGE,{'control':w/'control'},'/control native > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','native')
   if gzip.decompress((out/'native/control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('native guest failed')
  transport.guest(out,w,IMAGE,{'control':w/'control','component.o':w/'component.o'},'/control /component.o > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc','compiled')
  if gzip.decompress((out/'compiled/control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('compiled guest failed')
 finally:
  with tarfile.open(out/'work.tar.gz','w:gz') as t:t.add(w,arcname='work')
 print(out,flush=True)
if __name__=='__main__':main()
