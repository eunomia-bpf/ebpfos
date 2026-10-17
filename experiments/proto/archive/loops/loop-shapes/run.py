#!/usr/bin/env python3
import argparse,gzip,json,re,shutil,sys,tarfile
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file());sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as wk
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--loader',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);work=a.out/'work';work.mkdir(exist_ok=True)
 (work/'loader').symlink_to(a.loader.resolve());(a.out/'kvm').mkdir(exist_ok=True)
 def invoke(cmd,name):
  rc,msg=wk.invoke(cmd,a.out/(name+'.gz'))
  if rc:raise RuntimeError(msg)
 for mode in range(8):
  invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-DMODE='+str(mode),'-c',HERE / 'shapes.c','-o',work/'shape.o'],f'compile-{mode}')
  wk.packed(a.out/'load-objects'/f'{mode}.o.gz',(work/'shape.o').read_bytes())
 measurements=wk.guest(work,a.out,list(range(8)),'shapes',1);rows=[]
 for mode,row in measurements.items():
  raw=row.pop('verifier_log');row.pop('libbpf_log')
  msg,insn=wk.verifier_failure(raw)
  row.update(mode=mode,root_checked=bool(re.search(r"Func#\d+ \('loop_shape'\) is safe",raw)),diagnostic=msg if row['rc'] else '',statistics=re.findall(r'processed .*',raw))
  rows.append(row)
 wk.packed(a.out/'shapes.json.gz',json.dumps(rows,indent=2).encode());shutil.rmtree(work)
 print(json.dumps(rows,indent=2),flush=True)
 for chunk in [1,16,64,256,4096]:
  run=a.out/f'chunk-{chunk}';run.mkdir(exist_ok=True);work=run/'work';work.mkdir(exist_ok=True)
  invoke(['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-DCHUNK='+str(chunk),'-c',HERE / 'steps.bpf.c','-o',work/'step.o'],f'step-{chunk}')
  invoke(['clang++-18','-O2','-static','-DCHUNK='+str(chunk),'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'steps.cpp',wk.CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/'loader'],f'loader-{chunk}')
  wk.packed(run/'load-objects/0.o.gz',(work/'step.o').read_bytes());(run/'kvm').mkdir(exist_ok=True)
  wk.guest(work,run,[0],'steps',1)
  with tarfile.open(run/'kvm/steps.tar.gz','r:gz') as f:raw=f.extractfile('./0.libbpf').read().decode(errors='replace')
  wk.packed(run/'timing.txt.gz',raw.encode())
  if 'result=match' not in raw:raise RuntimeError(raw[-1000:])
  shutil.rmtree(work);print(raw.splitlines()[-1],flush=True)
if __name__=='__main__':main()
