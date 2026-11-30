#!/usr/bin/env python3
import argparse,gzip,json,re,shutil,sys,subprocess
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file());sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
import run as wk
def main():
 p=argparse.ArgumentParser();p.add_argument('--loader',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);work=a.out/'work';work.mkdir(exist_ok=True)
 (work/'loader').unlink(missing_ok=True);(work/'loader').symlink_to(a.loader.resolve());(a.out/'kvm').mkdir(exist_ok=True)
 rows={}
 for i,(frame,chain,tail) in enumerate([(320,0,0),(224,1,0),(256,1,0),(320,1,0),(256,1,1),(320,1,1)]):
  argv=['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-fstack-size-section','-DFRAME='+str(frame),'-DCHAIN='+str(chain),'-DTAIL='+str(tail),'-c',Path(__file__).with_name('chain.c'),'-o',work/'chain.o']
  rc,msg=wk.invoke(argv,a.out/f'compile-{i}.gz')
  if rc:raise RuntimeError(msg)
  raw=subprocess.check_output(['llvm-readobj-18','--stack-sizes',work/'chain.o'],text=True)
  wk.packed(a.out/f'sizes-{i}.txt.gz',raw.encode())
  rows[i]=dict(frame=frame,chain=chain,tail_call_present=bool(tail),frames=[dict(function=n,size=int(s,16)) for n,s in re.findall(r'Functions: \[([^\]]+)\]\s+Size: (0x[0-9a-fA-F]+)',raw)])
  wk.packed(a.out/'load-objects'/f'{i}.o.gz',(work/'chain.o').read_bytes())
 measured=wk.guest(work,a.out,list(rows),'chain',1)
 for i,row in measured.items():
  raw=row.pop('verifier_log');row.pop('libbpf_log');rows[i].update(row,diagnostic=wk.verifier_failure(raw)[0] if row['rc'] else '',statistics=re.findall(r'processed .*',raw))
 wk.packed(a.out/'rows.json.gz',json.dumps(rows,indent=2).encode());shutil.rmtree(work)
 print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
