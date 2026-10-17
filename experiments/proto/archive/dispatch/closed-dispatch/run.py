#!/usr/bin/env python3
"""Four tiny fixtures, sequential stock KVM guests; no canonical IR extraction."""
import argparse,gzip,json,re,shutil,sys,tarfile
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
HERE=Path(__file__).resolve().parent
CONTROL=HERE / '../../performance/code-quality'
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 a.out.mkdir(parents=True,exist_ok=True);results=[]
 for targets,mode in [(2,0),(2,1),(8,1),(64,1)]:
  run=a.out/f'n{targets}-m{mode}';run.mkdir(exist_ok=True);work=run/'work';work.mkdir(exist_ok=True)
  def invoke(cmd,name):
   rc,msg=wk.invoke(cmd,run/(name+'.gz'))
   if rc:raise RuntimeError(msg)
  native_mode=0 if mode==0 else 2
  invoke(['clang-18','-O2','-g','-DTARGETS='+str(targets),'-DMODE='+str(native_mode),'-c',HERE/'work.c','-o',work/'native.o'],'native')
  invoke(['llvm-objdump-18','-dr',work/'native.o'],'native-disassembly')
  invoke(['clang-18','-target','bpf','-O2','-g','-DTARGETS='+str(targets),'-DMODE='+str(mode),'-emit-llvm','-c',HERE/'work.c','-o',work/'functions.bc'],'functions')
  invoke(['clang-18','-target','bpf','-O2','-g','-Dhex_to_bin=dispatch_work','-emit-llvm','-c',CONTROL/'bench.bpf.c','-o',work/'bench.bc'],'wrapper')
  invoke(['llvm-link-18',work/'functions.bc',work/'bench.bc','-o',work/'combined.bc'],'link')
  invoke(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'combined.bc','-o',work/'bench.o'],'bpf')
  invoke(['clang++-18','-O2','-static','-Dhex_to_bin=dispatch_work','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',CONTROL/'bench.cpp',work/'native.o',wk.CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'loader'],'harness')
  wk.packed(run/'load-objects/0.o.gz',(work/'bench.o').read_bytes());(run/'kvm').mkdir(exist_ok=True)
  wk.guest(work,run,[0],'timing',1)
  with tarfile.open(run/'kvm/timing.tar.gz','r:gz') as f:
   raw=f.extractfile('./0.libbpf').read().decode(errors='replace')
   verifier=f.extractfile('./0.verifier').read().decode(errors='replace')
  wk.packed(run/'timing.txt.gz',raw.encode())
  sums=re.search(r'native_sum=(-?\d+) bpf_sum=(-?\d+)',raw)
  row=dict(targets=targets,bpf_mode='direct' if mode==0 else 'switch',native_mode='direct' if mode==0 else 'indirect',executed=bool(sums),correct=bool(sums and sums[1]==sums[2]),summary=raw.splitlines()[-2:],verifier_tail=verifier[-500:])
  results.append(row);wk.packed(a.out/'results.json.gz',json.dumps(results,indent=2).encode())
  if not row['correct']:raise RuntimeError('timing missing or incorrect: '+raw[-1500:])
  wk.packed(run/'native.o.gz',(work/'native.o').read_bytes())
  shutil.rmtree(work);print(json.dumps(row),flush=True)
if __name__=='__main__':main()
