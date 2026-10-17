#!/usr/bin/env python3
"""One complete saved scalar function; stock loads and actual JIT completion."""
import argparse,csv,gzip,importlib.util,json,shlex,subprocess,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def invoke(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-3000:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--execution-image',type=Path,default=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage');a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);w=out/'work';w.mkdir()
 try:
  for name in ['run.py','shape.cpp','execute.cpp','native.cpp','cases.h']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
  saved=ROOT/'results/proto-gcd-source-bound-20261011/unit.bc.gz';unit=gzip.decompress(saved.read_bytes());(w/'unit.bc').write_bytes(unit);packed(out/'unit.bc.gz',unit)
  packed(out/'unit.ll.gz',invoke(out,['llvm-dis-18',w/'unit.bc','-o','-'],'input-ir'))
  invoke(out,['clang++-18','--version'],'compiler');invoke(out,['qemu-system-x86_64','--version'],'qemu-version')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'shape.cpp','-o',w/'shape'],'shape-build')
  native=[]
  for q in [0,1,4,16]:
   bc=w/f'native-{q}.bc';obj=w/f'native-{q}.o';invoke(out,[w/'shape',w/'unit.bc','native',q,bc],f'native-{q}-shape');invoke(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',bc,'-o',obj],f'native-{q}-codegen');packed(out/f'native-{q}.bc.gz',bc.read_bytes());packed(out/f'native-{q}.o.gz',obj.read_bytes());native.append(obj)
  shape=next(csv.DictReader(gzip.decompress((out/'native-1-shape.log.gz').read_bytes()).decode().splitlines()[1:3]));slots=int(shape['slots'])
  common=['clang++-18','-O2','-std=c++17','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include'];libs=[CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
  invoke(out,['clang++-18','-O2','-std=c++17','-static',HERE / 'native.cpp',native[0],'-o',w/'executor'],'native-source-build')
  source=ROOT/'experiments/proto/archive/native-abi/memcmp-length-proof/load.cpp';packed(out/'load.cpp.gz',source.read_bytes());invoke(out,[*common,source,*libs,'-o',w/'loader'],'load-build')
  for q in [0,1,4,16]:
   bc=w/f'{q}.bc';obj=w/f'{q}.o';invoke(out,[w/'shape',w/'unit.bc','bpf',q,bc],f'{q}-shape');invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',bc,'-o',obj],f'{q}-codegen');packed(out/f'{q}.bc.gz',bc.read_bytes());packed(out/f'{q}.o.gz',obj.read_bytes());packed(out/f'{q}.ll.gz',invoke(out,['llvm-dis-18',bc,'-o','-'],f'{q}-ir'));invoke(out,['llvm-readobj-18','--stack-sizes',obj],f'{q}-stack');invoke(out,['llvm-objdump-18','-dr',obj],f'{q}-disassembly')
  path=ROOT/'experiments/proto/atomic-or-retry-collapse/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  for name,data in transport.guest(out,w,ids=[0,1,4,16],label='stock').items():packed(out/'stock'/(name+'.gz'),data)
  dispatch=w/'native-dispatch';dispatch.write_text('#!/bin/busybox sh\n/executor\n');dispatch.chmod(0o755)
  reference=transport.guest(out,w,ids=[0],execute=dispatch,label='native')
  for name,data in reference.items():packed(out/'native'/(name+'.gz'),data)
  if int(reference['0.rc'])!=0:raise RuntimeError('separate native source comparison failed')
  invoke(out,[*common,'-DSTATE_SLOTS='+str(slots),HERE / 'execute.cpp',*native[1:],*libs,'-o',w/'executor'],'executor-build')
  dispatch=w/'execution-dispatch';dispatch.write_bytes(b"#!/bin/busybox sh\n/bin/busybox cat > /oracle.csv <<'NATIVE_RESULTS'\n"+reference['0.csv']+b'NATIVE_RESULTS\n/executor "$1"\n');dispatch.chmod(0o755)
  image=a.execution_image.resolve();image_build=image.parents[3]
  for name in ['.config','include/generated/compile.h','include/generated/utsrelease.h']:
   if (image_build/name).exists():packed(out/('execution-'+name.replace('/','-')+'.gz'),(image_build/name).read_bytes())
  for name,data in transport.guest(out,w,ids=[1,4,16],execute=dispatch,label='execution',image=image).items():packed(out/'execution'/(name+'.gz'),data)
  codes={q:int(gzip.decompress((out/f'execution/{q}.rc.gz').read_bytes()).strip()) for q in [1,4,16]};packed(out/'completion.json.gz',json.dumps(dict(guests=3,execution_rc=codes)).encode());print('Stock verdicts, separate native oracle and JIT completion runs: '+str(codes),flush=True)
  if any(codes.values()):raise RuntimeError('JIT completion comparison failed')
 finally:
  with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
if __name__=='__main__':main()
