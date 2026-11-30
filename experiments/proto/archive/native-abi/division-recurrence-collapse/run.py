#!/usr/bin/env python3
"""One saved division recurrence; separate native and stock KVM guests."""
import argparse,gzip,importlib.util,json,shlex,subprocess,tarfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def invoke(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-3000:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 try:
  for n in ['run.py','shape.cpp','native.cpp']:packed(out/(n+'.gz'),(HERE/n).read_bytes())
  for n in ['kernel/lib/math/div64.c','kernel/include/vdso/math64.h']:packed(out/(Path(n).name+'.gz'),(ROOT/n).read_bytes())
  with gzip.open(ROOT/'results/wk-20261011T002309Z/per-function.jsonl.gz','rt') as f:
   for line in f:
    row=json.loads(line)
    if row['function']=='iter_div_u64_rem':break
   else:raise RuntimeError('WK row absent')
  packed(out/'wk-row.json.gz',json.dumps(row).encode());key=row['compilation_cache_key']
  with zipfile.ZipFile(ROOT/'results/wk-cache/records'/key[:2]/(key+'.zip')) as z:record=json.loads(z.read('record.json'))
  packed(out/'cache-record.json.gz',json.dumps(record).encode());h=record['outputs']['unit'];unit=gzip.decompress((ROOT/'results/wk-cache/blobs'/h[:2]/(h+'.gz')).read_bytes());packed(out/'unit.bc.gz',unit);(w/'unit.bc').write_bytes(unit)
  driver=w/'driver';driver.write_bytes(gzip.decompress((ROOT/'results/proto-bitmap-word-loop-20261011/driver.gz').read_bytes()));driver.chmod(0o755);packed(out/'driver.gz',driver.read_bytes())
  invoke(out,['clang++-18','--version'],'compiler');invoke(out,['qemu-system-x86_64','--version'],'qemu-version')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'shape.cpp','-o',w/'shape'],'shape-build')
  native=[]
  for shape in ['original','collapse','bad']:
   bc=w/f'native-{shape}.bc';obj=w/f'native-{shape}.o';invoke(out,[w/'shape',w/'unit.bc',shape,'native','unrestricted',bc],f'native-{shape}-shape');invoke(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',bc,'-o',obj],f'native-{shape}-codegen')
   packed(out/f'native-{shape}.bc.gz',bc.read_bytes());packed(out/f'native-{shape}.o.gz',obj.read_bytes());invoke(out,['objdump','-dr',obj],f'native-{shape}-disassembly');native.append(obj)
  invoke(out,['clang++-18','-O2','-std=c++17','-static',HERE / 'native.cpp',*native,'-o',w/'executor'],'native-build');invoke(out,['objdump','-dr',w/'executor'],'executor-disassembly')
  common=['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include'];libs=[CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
  for name in ['load','btf']:
   src=ROOT/'archive/experiments/proto/archive/native-abi/memcmp-length-proof'/(name+'.cpp');packed(out/(name+'.cpp.gz'),src.read_bytes());invoke(out,[*common,src,*libs,'-o',w/('loader' if name=='load' else name)],name+'-build')
  invoke(out,[driver,'--input',w/'unit.bc','--entry','iter_div_u64_rem','--btf',CANONICAL/'vmlinux.btf','--out',w/'driver.bc'],'driver')
  configurations=[('original','global','unrestricted'),('original','static','64'),('original','static','4096'),('collapse','global','unrestricted'),('collapse','global','positive'),('collapse','static','positive')];variants=[]
  for i,(shape,mode,bound) in enumerate(configurations):
   bc=w/f'{i}.bc';obj=w/f'{i}.o';invoke(out,[w/'shape',w/'driver.bc',shape,mode,bound,bc],f'{i}-shape');invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',bc,'-o',obj],f'{i}-codegen')
   packed(out/f'{i}.bc.gz',bc.read_bytes());packed(out/f'{i}.o.gz',obj.read_bytes());packed(out/f'{i}.ll.gz',invoke(out,['llvm-dis-18',bc,'-o','-'],f'{i}-ir'));invoke(out,['llvm-objdump-18','-dr',obj],f'{i}-disassembly');invoke(out,['llvm-readobj-18','--stack-sizes',obj],f'{i}-stack');packed(out/f'{i}-btf.csv.gz',invoke(out,[w/'btf',obj],f'{i}-btf'))
   variants.append(dict(object=i,shape=shape,linkage=mode,caller=bound))
  packed(out/'variants.json.gz',json.dumps(variants).encode())
  path=ROOT/'archive/experiments/proto/atomic-or-retry-collapse/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('division_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  dispatch=w/'dispatch';dispatch.write_text('#!/bin/busybox sh\n/executor\n');dispatch.chmod(0o755)
  for name,b in transport.guest(out,w,ids=[0],execute=dispatch,label='native').items():packed(out/'native'/(name+'.gz'),b)
  if gzip.decompress((out/'native/0.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('native mismatch')
  for name,b in transport.guest(out,w,ids=range(len(variants)),label='stock').items():packed(out/'loads'/(name+'.gz'),b)
  packed(out/'completion.json.gz',json.dumps(dict(completed_loads=len(variants),native_executors=1,bpf_executions=0)).encode());print('Native controls and six stock loads complete',flush=True)
 finally:
  with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
if __name__=='__main__':main()
