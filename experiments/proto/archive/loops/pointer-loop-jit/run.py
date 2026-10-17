#!/usr/bin/env python3
"""Six retained real loop steps, private map fixtures and stock-JIT execution."""
import argparse,base64,gzip,importlib.util,json,shlex,subprocess,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def invoke(out,args,name):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+': '+p.stderr.decode(errors='replace')[-2500:])
 return p.stdout
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--execution-image',type=Path,default=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage');a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);w=out/'work';w.mkdir()
 try:
  for name in ['run.py','wrapper.cpp','execute.cpp']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
  invoke(out,['clang++-18','--version'],'compiler');invoke(out,['qemu-system-x86_64','--version'],'qemu-version')
  flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],text=True))
  invoke(out,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'wrapper.cpp','-o',w/'wrapper'],'wrapper-build')
  common=['clang++-18','-O2','-std=c++17','-static','-ffunction-sections','-Wl,--gc-sections','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include'];libs=[CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd']
  source=ROOT/'experiments/proto/archive/native-abi/division-recurrence-collapse/stats_load.cpp';packed(out/'load.cpp.gz',source.read_bytes());invoke(out,[*common,source,*libs,'-o',w/'loader'],'loader-build')
  evidence={}
  for kind,attempt in [('zone',2),('xarray',3)]:
   previous=ROOT/f'results/proto-{kind}-compiled-steps-20261011/attempt-{attempt}';evidence[kind]=str(previous)
   for name in ['shape.cpp','native.cpp']:
    packed(out/(kind+'-'+name+'.gz'),(ROOT/f'experiments/proto/{kind}-compiled-steps'/name).read_bytes())
   native=[]
   for q in [0,1,4,16]:
    obj=w/f'{kind}-native-{q}.o';obj.write_bytes(gzip.decompress((previous/f'native-{q}.o.gz').read_bytes()));packed(out/(obj.name+'.gz'),obj.read_bytes());native.append(obj)
   defines=['-DPROTO_ZONE','-DSTATE_SLOTS=34','-DZONE_BYTES=1216','-DZONE_HIGHATOMIC_OFFSET=48','-DZONE_RESERVE_OFFSET=56','-DZONE_FREE_AREA_OFFSET=192','-DAREA_BYTES=72','-DAREA_NR_FREE_OFFSET=64','-DLIST_BYTES=16'] if kind=='zone' else ['-DSTATE_SLOTS=56']
   invoke(out,[*common,*defines,HERE / 'execute.cpp',*native,*libs,'-o',w/(kind+'-executor')],kind+'-executor-build')
   for q,index in [(1,1 if kind=='zone' else 2),(4,2 if kind=='zone' else 3),(16,3 if kind=='zone' else 4)]:
    number=([1,4,16].index(q)+(0 if kind=='zone' else 3));bc=w/f'{kind}-{q}-saved.bc';bc.write_bytes(gzip.decompress((previous/f'{index}.bc.gz').read_bytes()));packed(out/(bc.name+'.gz'),bc.read_bytes())
    invoke(out,[w/'wrapper',bc,kind,q,w/f'{number}.bc'],f'{number}-wrapper');invoke(out,['llc-18','-mtriple=bpf','-mcpu=v3','-stack-size-section','-filetype=obj',w/f'{number}.bc','-o',w/f'{number}.o'],f'{number}-codegen')
    packed(out/f'{number}.bc.gz',(w/f'{number}.bc').read_bytes());packed(out/f'{number}.o.gz',(w/f'{number}.o').read_bytes());packed(out/f'{number}.ll.gz',invoke(out,['llvm-dis-18',w/f'{number}.bc','-o','-'],f'{number}-ir'));invoke(out,['llvm-objdump-18','-dr',w/f'{number}.o'],f'{number}-disassembly')
  packed(out/'native-evidence.json.gz',json.dumps(evidence).encode())
  source=ROOT/'experiments/proto/atomic-or-retry-collapse/run.py';packed(out/'transport.py.gz',source.read_bytes());spec=importlib.util.spec_from_file_location('transport',source);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
  for name,data in transport.guest(out,w,ids=range(6),label='stock').items():packed(out/'stock'/(name+'.gz'),data)
  codes={}
  for kind,numbers in [('zone',[0,1,2]),('xarray',[3,4,5])]:
   reference=gzip.decompress((Path(evidence[kind])/'native/0.csv.gz').read_bytes());packed(out/(kind+'-native-reference.csv.gz'),reference)
   dispatch=w/(kind+'-dispatch');script=b'#!/bin/busybox sh\n/bin/busybox cat > /oracle.csv <<\'NATIVE_RESULTS\'\n'+reference+b'NATIVE_RESULTS\n'
   script+=b'case "$1" in\n'+b''.join(f'/objects/{i}.o) quantum={q};;\n'.encode() for i,q in zip(numbers,[1,4,16]))+b'esac\n/executor "$1" "$quantum"\n'
   dispatch.write_bytes(script);dispatch.chmod(0o755);(w/'executor').write_bytes((w/(kind+'-executor')).read_bytes());(w/'executor').chmod(0o755)
   for name,data in transport.guest(out,w,ids=numbers,execute=dispatch,label=kind,image=a.execution_image.resolve()).items():packed(out/kind/(name+'.gz'),data)
   codes[kind]={i:int(gzip.decompress((out/kind/f'{i}.rc.gz').read_bytes()).strip()) for i in numbers}
  packed(out/'completion.json.gz',json.dumps(codes).encode());print('KVM comparisons: '+str(codes),flush=True)
  if any(v for group in codes.values() for v in group.values()):raise RuntimeError('execution comparison failed')
 finally:
  with tarfile.open(out/'work.tar.gz','w:gz') as t:t.add(w,arcname='work')
if __name__=='__main__':main()
