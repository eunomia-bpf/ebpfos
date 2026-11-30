#!/usr/bin/env python3
"""Ten selected memcmp load controls; no whole-image batch or execution."""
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
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
 out=a.out.resolve();out.mkdir(exist_ok=a.resume);w=out/'work';w.mkdir(exist_ok=a.resume)
 with gzip.open(ROOT/'results/wk-20261011T002309Z/per-function.jsonl.gz','rt') as stream:
  for line in stream:
   row=json.loads(line)
   if row['function']=='memcmp':break
  else:raise RuntimeError('Selected WK row absent')
 packed(out/'wk-row.json.gz',json.dumps(row).encode())
 key=row['compilation_cache_key'];recordpath=ROOT/'results/wk-cache/records'/key[:2]/(key+'.zip')
 with zipfile.ZipFile(recordpath) as archive:record=json.loads(archive.read('record.json'))
 packed(out/'cache-record.json.gz',json.dumps(record).encode())
 h=record['outputs']['unit'];unit=gzip.decompress((ROOT/'results/wk-cache/blobs'/h[:2]/(h+'.gz')).read_bytes())
 packed(out/'input-unit.bc.gz',unit);(w/'input-unit.bc').write_bytes(unit)
 driver=w/'driver';driver.write_bytes(gzip.decompress((ROOT/'results/proto-bitmap-word-loop-20261011/driver.gz').read_bytes()));driver.chmod(0o755)
 packed(out/'driver.gz',driver.read_bytes())
 for name in ['run.py','shape.cpp','load.cpp','btf.cpp']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 invoke(out,[driver,'--input',w/'input-unit.bc','--entry','memcmp','--btf',CANONICAL/'vmlinux.btf','--out',w/'input-driver.bc'],'driver')
 invoke(out,['clang++-18','--version'],'compiler')
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'shape.cpp','-o',w/'shape'],'shape-build')
 common=['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
 libs=[CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
 for name in ['load','btf']:invoke(out,[*common,HERE/(name+'.cpp'),*libs,'-o',w/('loader' if name=='load' else name)],name+'-build')
 configurations=[('global','unbounded','original'),('global','64','original'),('static','unbounded','original'),
  ('static','7','original'),('static','8','original'),('static','64','original'),('static','512','original'),('static','4096','original'),
  ('static','512','indvars'),('static','4096','indvars')]
 variants=[]
 for i,(linkage,bound,shape) in enumerate(configurations):
  bc=w/f'{i}.bc'
  invoke(out,[w/'shape',w/'input-driver.bc',linkage,bound,bc],str(i)+'-shape')
  if shape=='indvars':
   changed=w/'cleaned.bc';invoke(out,['opt-18','-passes=function(loop-simplify,lcssa,loop(indvars)),verify',bc,'-o',changed],str(i)+'-indvars');changed.replace(bc)
  invoke(out,['opt-18','-passes=verify',bc,'-disable-output'],str(i)+'-verify')
  packed(out/f'{i}.bc.gz',bc.read_bytes());packed(out/f'{i}.ll.gz',invoke(out,['llvm-dis-18',bc,'-o','-'],str(i)+'-ir'))
  invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',bc,'-o',w/f'{i}.o'],str(i)+'-codegen')
  packed(out/f'{i}.o.gz',(w/f'{i}.o').read_bytes())
  invoke(out,['llvm-objdump-18','-dr',w/f'{i}.o'],str(i)+'-disassembly')
  invoke(out,['llvm-readobj-18','--stack-sizes',w/f'{i}.o'],str(i)+'-stack')
  packed(out/(str(i)+'-btf.csv.gz'),invoke(out,[w/'btf',w/f'{i}.o'],str(i)+'-btf'))
  variants.append(dict(object=i,linkage=linkage,max_length=bound,shape=shape))
 packed(out/'variants.json.gz',json.dumps(variants).encode())
 transportpath=ROOT/'archive/experiments/proto/atomic-or-retry-collapse/run.py'
 spec=importlib.util.spec_from_file_location('transport',transportpath);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 packed(out/'transport.py.gz',transportpath.read_bytes())
 members=transport.guest(out,w,ids=range(len(variants)),label='stock')
 for name,data in members.items():packed(out/'loads'/(name+'.gz'),data)
 with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
 packed(out/'completion.json.gz',json.dumps(dict(label='stock',completed_loads=10,bpf_entry_executions=0)).encode())
 print('Ten stock KVM loads complete; no BPF entry executed',flush=True)
if __name__=='__main__':main()
