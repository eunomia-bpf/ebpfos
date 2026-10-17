#!/usr/bin/env python3
"""One saved binary-GCD body; source-bound and scalar-boundary controls."""
import argparse,gzip,importlib.util,json,shlex,subprocess,tarfile,zipfile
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
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir()
 try:
  for n in ['run.py','shape.cpp','native.cpp']:packed(out/(n+'.gz'),(HERE/n).read_bytes())
  packed(out/'linux-gcd.c.gz',(ROOT/'kernel/lib/math/gcd.c').read_bytes())
  with gzip.open(ROOT/'results/wk-20261011T002309Z/per-function.jsonl.gz','rt') as f:
   for line in f:
    row=json.loads(line)
    if row['function']=='gcd':break
   else:raise RuntimeError('WK gcd row absent')
  packed(out/'wk-row.json.gz',json.dumps(row).encode());key=row['compilation_cache_key']
  with zipfile.ZipFile(ROOT/'results/wk-cache/records'/key[:2]/(key+'.zip')) as z:record=json.loads(z.read('record.json'))
  packed(out/'cache-record.json.gz',json.dumps(record).encode());h=record['outputs']['unit'];unit=gzip.decompress((ROOT/'results/wk-cache/blobs'/h[:2]/(h+'.gz')).read_bytes());packed(out/'unit.bc.gz',unit);(w/'unit.bc').write_bytes(unit)
  driver=w/'driver';driver.write_bytes(gzip.decompress((ROOT/'results/proto-bitmap-word-loop-20261011/driver.gz').read_bytes()));driver.chmod(0o755);packed(out/'driver.gz',driver.read_bytes())
  invoke(out,['clang++-18','--version'],'compiler');invoke(out,['qemu-system-x86_64','--version'],'qemu-version')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'shape.cpp','-o',w/'shape'],'shape-build')
  native=[]
  for shape in range(6):
   bound=4 if shape==5 else 65;bc=w/f'native-{shape}.bc';obj=w/f'native-{shape}.o'
   invoke(out,[w/'shape',w/'unit.bc',shape,'native',bound,bc],f'native-{shape}-shape');invoke(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',bc,'-o',obj],f'native-{shape}-codegen')
   packed(out/f'native-{shape}.bc.gz',bc.read_bytes());packed(out/f'native-{shape}.o.gz',obj.read_bytes());invoke(out,['objdump','-dr',obj],f'native-{shape}-disassembly');native.append(obj)
  invoke(out,['clang++-18','-O2','-static',HERE / 'native.cpp',*native,'-o',w/'executor'],'native-build')
  common=['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include'];libs=[CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
  for name in ['load','btf']:
   source=ROOT/'experiments/proto/archive/native-abi/memcmp-length-proof'/(name+'.cpp');packed(out/(name+'.cpp.gz'),source.read_bytes());invoke(out,[*common,source,*libs,'-o',w/('loader' if name=='load' else name)],name+'-build')
  invoke(out,[driver,'--input',w/'unit.bc','--entry','gcd','--btf',CANONICAL/'vmlinux.btf','--out',w/'driver.bc'],'driver')
  variants=[]
  for shape in range(5):
   bc=w/f'{shape}.bc';obj=w/f'{shape}.o'
   invoke(out,[w/'shape',w/'driver.bc',shape,'bpf',65,bc],str(shape)+'-shape');invoke(out,['opt-18','-passes=verify',bc,'-disable-output'],str(shape)+'-verify')
   invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',bc,'-o',obj],str(shape)+'-codegen')
   packed(out/f'{shape}.bc.gz',bc.read_bytes());packed(out/f'{shape}.o.gz',obj.read_bytes());packed(out/f'{shape}.ll.gz',invoke(out,['llvm-dis-18',bc,'-o','-'],str(shape)+'-ir'))
   invoke(out,['opt-18','-passes=print<loops>',bc,'-disable-output'],str(shape)+'-loops');invoke(out,['llvm-objdump-18','-dr',obj],str(shape)+'-disassembly');invoke(out,['llvm-readobj-18','--stack-sizes',obj],str(shape)+'-stack');packed(out/f'{shape}-btf.csv.gz',invoke(out,[w/'btf',obj],str(shape)+'-btf'))
   variants.append(dict(object=shape,branch='complete' if not shape else 'fast only',unfold_visits=65 if shape in [2,4] else 0,outlined=shape in [3,4]))
  packed(out/'variants.json.gz',json.dumps(variants).encode())
  path=ROOT/'experiments/proto/atomic-or-retry-collapse/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('gcd_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  dispatch=w/'dispatch';dispatch.write_text('#!/bin/busybox sh\n/executor\n');dispatch.chmod(0o755)
  for name,b in transport.guest(out,w,ids=[0],execute=dispatch,label='native').items():packed(out/'native'/(name+'.gz'),b)
  assert gzip.decompress((out/'native/0.rc.gz').read_bytes()).strip()==b'0'
  for name,b in transport.guest(out,w,ids=range(5),label='stock').items():packed(out/'loads'/(name+'.gz'),b)
  assert all((out/f'loads/{i}.json.gz').exists() for i in range(5));packed(out/'completion.json.gz',json.dumps(dict(completed_loads=5,native_executors=1,bpf_executions=0)).encode());print('Native completion and five stock loads complete',flush=True)
 finally:
  with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
if __name__=='__main__':main()
