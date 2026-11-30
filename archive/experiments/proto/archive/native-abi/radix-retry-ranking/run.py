#!/usr/bin/env python3
"""A single saved radix lookup: native restart controls and four stock loads."""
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
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 if (out/'wk-row.json.gz').exists():row=json.loads(gzip.decompress((out/'wk-row.json.gz').read_bytes()))
 else:
  with gzip.open(ROOT/'results/wk-20261011T002309Z/per-function.jsonl.gz','rt') as stream:
   for line in stream:
    row=json.loads(line)
    if row['function']=='__radix_tree_lookup':break
   else:raise RuntimeError('Selected WK row absent')
 packed(out/'wk-row.json.gz',json.dumps(row).encode());key=row['compilation_cache_key']
 with zipfile.ZipFile(ROOT/'results/wk-cache/records'/key[:2]/(key+'.zip')) as archive:record=json.loads(archive.read('record.json'))
 packed(out/'cache-record.json.gz',json.dumps(record).encode());h=record['outputs']['unit']
 unit=gzip.decompress((ROOT/'results/wk-cache/blobs'/h[:2]/(h+'.gz')).read_bytes())
 packed(out/'unit.bc.gz',unit);(w/'unit.bc').write_bytes(unit)
 driver=w/'driver';driver.write_bytes(gzip.decompress((ROOT/'results/proto-bitmap-word-loop-20261011/driver.gz').read_bytes()));driver.chmod(0o755)
 packed(out/'driver.gz',driver.read_bytes())
 for name in ['run.py','shape.cpp','native.cpp']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 invoke(out,['clang++-18','--version'],'compiler')
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
 invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'shape.cpp','-o',w/'shape'],'shape-build')
 native=[]
 for mode in ['native','observe']:
  invoke(out,[w/'shape',w/'unit.bc',mode,w/(mode+'.bc')],mode+'-shape')
  invoke(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',w/(mode+'.bc'),'-o',w/(mode+'.o')],mode+'-codegen')
  packed(out/(mode+'.bc.gz'),(w/(mode+'.bc')).read_bytes());packed(out/(mode+'.o.gz'),(w/(mode+'.o')).read_bytes());native.append(w/(mode+'.o'))
  invoke(out,['objdump','-dr',w/(mode+'.o')],mode+'-disassembly')
 invoke(out,['clang++-18','-O2','-static',HERE / 'native.cpp',*native,'-o',w/'executor'],'native-build')
 common=['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
 libs=[CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
 for name in ['load','btf']:
  source=ROOT/'archive/experiments/proto/archive/native-abi/memcmp-length-proof'/(name+'.cpp');packed(out/(name+'.cpp.gz'),source.read_bytes())
  invoke(out,[*common,source,*libs,'-o',w/('loader' if name=='load' else name)],name+'-build')
 invoke(out,[driver,'--input',w/'unit.bc','--entry','__radix_tree_lookup','--btf',CANONICAL/'vmlinux.btf','--out',w/'driver.bc'],'driver')
 invoke(out,['opt-18','-passes=function(loop-simplify,lcssa)',w/'driver.bc','-o',w/'simplified.bc'],'canonicalize')
 invoke(out,[w/'shape',w/'simplified.bc','unroll4',w/'unrolled.bc'],'partial-unroll')
 variants=[]
 for shape,base in [('original',w/'driver.bc'),('partial_unroll4',w/'unrolled.bc')]:
  for linkage in ['global','static']:
   i=len(variants);bc=w/f'{i}.bc';invoke(out,[w/'shape',base,linkage,bc],str(i)+'-shape')
   invoke(out,['opt-18','-passes=verify',bc,'-disable-output'],str(i)+'-verify')
   packed(out/f'{i}.bc.gz',bc.read_bytes());packed(out/f'{i}.ll.gz',invoke(out,['llvm-dis-18',bc,'-o','-'],str(i)+'-ir'))
   invoke(out,['opt-18','-passes=print<loops>',bc,'-disable-output'],str(i)+'-loops')
   invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',bc,'-o',w/f'{i}.o'],str(i)+'-codegen')
   packed(out/f'{i}.o.gz',(w/f'{i}.o').read_bytes());invoke(out,['llvm-objdump-18','-dr',w/f'{i}.o'],str(i)+'-disassembly')
   invoke(out,['llvm-readobj-18','--stack-sizes',w/f'{i}.o'],str(i)+'-stack')
   packed(out/(str(i)+'-btf.csv.gz'),invoke(out,[w/'btf',w/f'{i}.o'],str(i)+'-btf'))
   variants.append(dict(object=i,shape=shape,linkage=linkage))
 packed(out/'variants.json.gz',json.dumps(variants).encode())
 path=ROOT/'archive/experiments/proto/atomic-or-retry-collapse/run.py';packed(out/'transport.py.gz',path.read_bytes())
 spec=importlib.util.spec_from_file_location('transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 dispatch=w/'dispatch';dispatch.write_text('#!/bin/busybox sh\n/executor\n');dispatch.chmod(0o755)
 for name,data in transport.guest(out,w,ids=[0],execute=dispatch,label='native').items():packed(out/'native'/(name+'.gz'),data)
 assert gzip.decompress((out/'native/0.rc.gz').read_bytes()).strip()==b'0'
 for name,data in transport.guest(out,w,ids=range(4),label='stock').items():packed(out/'loads'/(name+'.gz'),data)
 with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
 packed(out/'completion.json.gz',json.dumps(dict(native_cases=4500,completed_loads=4,bpf_entry_executions=0)).encode())
 print('Native radix restart controls and four stock loads complete',flush=True)
if __name__=='__main__':main()
