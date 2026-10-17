#!/usr/bin/env python3
"""One selected saved WK unit, native completion controls and five stock loads."""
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
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument("--skip-original-load",action="store_true");p.add_argument("--native-only",action="store_true");a=p.parse_args()
 out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 try:
  previous=ROOT/'results/proto-core-verifier-loop-cuts-20261010/pgdat_balanced-original-real-callee-ir.gz'
  packed(out/'input-ir.log.gz',gzip.decompress(previous.read_bytes()))
  text=gzip.decompress(previous.read_bytes()).decode().split('\n',1)[1]
  (w/'unit.ll').write_text(text)
  invoke(out,['llvm-as-18',w/'unit.ll','-o',w/'unit.bc'],'assemble-saved-unit')
  packed(out/'unit.bc.gz',(w/'unit.bc').read_bytes())
  driver=w/'driver';driver.write_bytes(gzip.decompress((ROOT/'results/proto-bitmap-word-loop-20261011/driver.gz').read_bytes()));driver.chmod(0o755)
  packed(out/'driver.gz',driver.read_bytes())
  for name in ['run.py','shape.cpp','native.cpp']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
  invoke(out,['clang++-18','--version'],'compiler')
  invoke(out,['qemu-system-x86_64','--version'],'qemu-version')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis'],text=True))
  invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'shape.cpp','-o',w/'shape'],'shape-build')
  native=[]
  for quantum in [0,1,4,16]:
   bc=w/f'native-{quantum}.bc';obj=w/f'native-{quantum}.o'
   invoke(out,[w/'shape',w/'unit.bc','native',quantum,bc],f'native-{quantum}-shape')
   invoke(out,['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',bc,'-o',obj],f'native-{quantum}-codegen')
   packed(out/f'native-{quantum}.bc.gz',bc.read_bytes());packed(out/f'native-{quantum}.o.gz',obj.read_bytes());native.append(obj)
  layout=list(csv.DictReader((w/'native-0.bc.layout.csv').open()));defines=[]
  for field,macro in [(1,'ZONE_BOOST'),(3,'ZONE_HIGHATOMIC'),(4,'ZONE_RESERVE'),(7,'ZONE_PERCPU'),(12,'ZONE_MANAGED'),(19,'ZONE_AREA'),(25,'ZONE_DRIFT'),(29,'ZONE_VMSTAT')]:
   row=next(r for r in layout if r['type']=='struct.zone' and int(r['field'])==field);defines.append('-D'+macro+'='+row['offset'])
  row=next(r for r in layout if r['type']=='struct.free_area' and r['field']=='1');defines.append('-DAREA_NR='+row['offset'])
  for typ,macro in [('struct.zone','ZONE_BYTES'),('struct.free_area','AREA_BYTES'),('struct.list_head','LIST_BYTES')]:
   row=next(r for r in layout if r['type']==typ);defines.append('-D'+macro+'='+row['size'])
  lines=gzip.decompress((out/'native-1-shape.log.gz').read_bytes()).decode().splitlines()[1:]
  shape=list(csv.DictReader(lines[:2]))[0]
  def decoded(name):return bytes.fromhex(name[9:]).decode() if name.startswith('__wk_btf_') else name
  phases=[l.split(',')[1] for l in lines[2:] if l.startswith('phase,') and decoded(l.split(',')[2])=='__zone_watermark_ok'];assert len(phases)==2,lines
  defines+=['-DSTATE_SLOTS='+shape['slots'],'-DCALLEE_PHASE_A='+phases[0],'-DCALLEE_PHASE_B='+phases[1]]
  packed(out/'layout.csv.gz',(w/'native-0.bc.layout.csv').read_bytes())
  invoke(out,['clang++-18','-O2','-std=c++17','-static',*defines,HERE / 'native.cpp',*native,'-o',w/'executor'],'native-build')
  common=['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  libs=[CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
  for name in ['load','btf']:
   source=ROOT/'experiments/proto/archive/native-abi/memcmp-length-proof'/(name+'.cpp');packed(out/(name+'.cpp.gz'),source.read_bytes())
   invoke(out,[*common,source,*libs,'-o',w/('loader' if name=='load' else name)],name+'-build')
  invoke(out,[driver,'--input',w/'unit.bc','--entry','pgdat_balanced','--btf',CANONICAL/'vmlinux.btf','--out',w/'driver.bc'],'driver')
  source=ROOT/'experiments/proto/archive/native-abi/division-recurrence-collapse/stats_load.cpp';packed(out/'stats_load.cpp.gz',source.read_bytes())
  invoke(out,[*common,source,*libs,'-o',w/'stats-loader'],'stats-load-build')
  variants=[]
  for i,(mode,quantum) in enumerate([('bpf',0),('caller-only',1),('bpf',1),('bpf',4),('bpf',16)]):
   invoke(out,[w/'shape',w/'driver.bc',mode,quantum,w/f'{i}.bc'],str(i)+'-shape')
   invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{i}.bc','-o',w/f'{i}.o'],str(i)+'-codegen')
   packed(out/f'{i}.bc.gz',(w/f'{i}.bc').read_bytes());packed(out/f'{i}.o.gz',(w/f'{i}.o').read_bytes())
   packed(out/f'{i}.ll.gz',invoke(out,['llvm-dis-18',w/f'{i}.bc','-o','-'],str(i)+'-ir'))
   invoke(out,['llvm-objdump-18','-dr',w/f'{i}.o'],str(i)+'-disassembly')
   invoke(out,['llvm-readobj-18','--stack-sizes',w/f'{i}.o'],str(i)+'-stack')
   packed(out/(str(i)+'-btf.csv.gz'),invoke(out,[w/'btf',w/f'{i}.o'],str(i)+'-btf'))
   variants.append(dict(object=i,kind='saved pgdat_balanced' if quantum==0 else mode,quantum=quantum))
  packed(out/'variants.json.gz',json.dumps(variants).encode())
  transportpath=ROOT/'experiments/proto/atomic-or-retry-collapse/run.py';packed(out/'transport.py.gz',transportpath.read_bytes())
  spec=importlib.util.spec_from_file_location('transport',transportpath);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  dispatch=w/'dispatch';dispatch.write_text('#!/bin/busybox sh\n/executor\n');dispatch.chmod(0o755)
  for name,data in transport.guest(out,w,ids=[0],execute=dispatch,label='native').items():packed(out/'native'/(name+'.gz'),data)
  assert gzip.decompress((out/'native/0.rc.gz').read_bytes()).strip()==b'0'
  if not a.native_only:
   if not a.skip_original_load:
    (w/'detailed-loader').write_bytes((w/'loader').read_bytes());(w/'detailed-loader').chmod(0o755)
    (w/'loader').write_bytes((w/'stats-loader').read_bytes())
    for name,data in transport.guest(out,w,ids=[0,1],label='original').items():packed(out/'loads'/(name+'.gz'),data)
    (w/'loader').write_bytes((w/'detailed-loader').read_bytes())
   for name,data in transport.guest(out,w,ids=range(2,5),label='stock').items():packed(out/'loads'/(name+'.gz'),data)
  packed(out/'completion.json.gz',json.dumps(dict(native_cases=6720,completed_loads=0 if a.native_only else 3 if a.skip_original_load else 5,bpf_entry_executions=0)).encode())
  print('Native controls complete; stock loads='+str(0 if a.native_only else 3 if a.skip_original_load else 5),flush=True)
 finally:
  with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
if __name__=='__main__':main()
