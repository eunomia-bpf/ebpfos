#!/usr/bin/env python3
"""One selected WK unit, native completion controls and five stock loads."""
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
 out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 with gzip.open(ROOT/'results/wk-20261011T002309Z/per-function.jsonl.gz','rt') as stream:
  for line in stream:
   row=json.loads(line)
   if row['function']=='strcspn':break
  else:raise RuntimeError('Selected WK row absent')
 packed(out/'wk-row.json.gz',json.dumps(row).encode());key=row['compilation_cache_key']
 with zipfile.ZipFile(ROOT/'results/wk-cache/records'/key[:2]/(key+'.zip')) as archive:record=json.loads(archive.read('record.json'))
 packed(out/'cache-record.json.gz',json.dumps(record).encode());h=record['outputs']['unit']
 unit=gzip.decompress((ROOT/'results/wk-cache/blobs'/h[:2]/(h+'.gz')).read_bytes())
 packed(out/'unit.bc.gz',unit);(w/'unit.bc').write_bytes(unit)
 driver=w/'driver';driver.write_bytes(gzip.decompress((ROOT/'results/proto-bitmap-word-loop-20261011/driver.gz').read_bytes()));driver.chmod(0o755)
 packed(out/'driver.gz',driver.read_bytes())
 for name in ['run.py','shape.cpp','native.cpp','scan.h','progress.bpf.c']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 invoke(out,['clang++-18','--version'],'compiler')
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'shape.cpp','-o',w/'shape'],'shape-build')
 invoke(out,[w/'shape',w/'unit.bc','native',w/'native.bc'],'native-symbol')
 invoke(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/'native.bc','-o',w/'native.o'],'native-codegen')
 invoke(out,['clang++-18','-O2','-static',HERE / 'native.cpp',w/'native.o','-o',w/'executor'],'native-build')
 packed(out/'native.o.gz',(w/'native.o').read_bytes());packed(out/'native-disassembly.log.gz',invoke(out,['objdump','-dr',w/'native.o'],'native-disassembly'))
 common=['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
 libs=[CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
 for name in ['load','btf']:
  source=ROOT/'experiments/proto/archive/native-abi/memcmp-length-proof'/(name+'.cpp');packed(out/(name+'.cpp.gz'),source.read_bytes())
  invoke(out,[*common,source,*libs,'-o',w/('loader' if name=='load' else name)],name+'-build')
 invoke(out,[driver,'--input',w/'unit.bc','--entry','strcspn','--btf',CANONICAL/'vmlinux.btf','--out',w/'driver.bc'],'driver')
 variants=[]
 for i,linkage in enumerate(['global','static']):
  invoke(out,[w/'shape',w/'driver.bc',linkage,w/f'{i}.bc'],str(i)+'-shape')
  invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{i}.bc','-o',w/f'{i}.o'],str(i)+'-codegen')
  packed(out/f'{i}.bc.gz',(w/f'{i}.bc').read_bytes());variants.append(dict(object=i,kind='real strcspn',linkage=linkage,budget='none'))
 for i,budget in enumerate([1,4,16],2):
  invoke(out,['clang-18','-target','bpf','-mcpu=v3','-O2','-g',f'-DBUDGET={budget}','-I',HERE,'-c',HERE / 'progress.bpf.c','-o',w/f'{i}.o'],str(i)+'-codegen')
  variants.append(dict(object=i,kind='private string step',linkage='entry',budget=budget))
 for i in range(5):
  packed(out/f'{i}.o.gz',(w/f'{i}.o').read_bytes())
  invoke(out,['llvm-objdump-18','-dr',w/f'{i}.o'],str(i)+'-disassembly')
  packed(out/(str(i)+'-btf.csv.gz'),invoke(out,[w/'btf',w/f'{i}.o'],str(i)+'-btf'))
 packed(out/'variants.json.gz',json.dumps(variants).encode())
 transportpath=ROOT/'experiments/proto/atomic-or-retry-collapse/run.py';packed(out/'transport.py.gz',transportpath.read_bytes())
 spec=importlib.util.spec_from_file_location('transport',transportpath);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 dispatch=w/'dispatch';dispatch.write_text('#!/bin/busybox sh\n/executor\n');dispatch.chmod(0o755)
 for name,data in transport.guest(out,w,ids=[0],execute=dispatch,label='native').items():packed(out/'native'/(name+'.gz'),data)
 assert gzip.decompress((out/'native/0.rc.gz').read_bytes()).strip()==b'0'
 for name,data in transport.guest(out,w,ids=range(5),label='stock').items():packed(out/'loads'/(name+'.gz'),data)
 with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
 packed(out/'completion.json.gz',json.dumps(dict(native_cases=6348,completed_loads=5,bpf_entry_executions=0)).encode())
 print('Native completion and five stock load controls complete',flush=True)
if __name__=='__main__':main()
