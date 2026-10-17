#!/usr/bin/env python3
"""Reuse U's measured typed-counter arithmetic; do not repeat its KVM run."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 raw=ROOT/'results/u-percpu-arithmetic-20261011/vector-footprint-fixed'
 arms=[]
 for mode in ('native','candidate'):
  assert gzip.decompress((raw/mode/'execution.rc.gz').read_bytes()).strip()==b'0'
  arms.append(list(csv.DictReader(io.StringIO(gzip.decompress((raw/mode/'execution.csv.gz').read_bytes()).decode()))))
 assert len(arms[0])==len(arms[1])==1024 and arms[0]==arms[1]
 assert all(r['errors']=='0' for arm in arms for r in arm)
 output=[]
 for cpu in range(4):
  selected=[r for r in arms[0] if int(r['cpu'])==cpu];wraps32=wraps64=0
  for r in selected:
   b=bytes.fromhex(r['object_bytes']);before=int.from_bytes(b[:8],'little');word=int.from_bytes(b[12:16],'little');full=int.from_bytes(b[16:24],'little');outword=int.from_bytes(b[44:48],'little');outfull=int.from_bytes(b[48:56],'little');amount=before^full
   assert outword==((word+(amount&0xffffffff)+1)&0xffffffff)
   assert outfull==((full+amount+1)&0xffffffffffffffff)
   assert b[:12]==b[32:44] and b[24:32]==b[56:64]
   wraps32+=word+(amount&0xffffffff)+1>0xffffffff;wraps64+=full+amount+1>0xffffffffffffffff
  output.append(dict(cpu=cpu,paired_records=len(selected),differences=0,model_errors=0,neighbor_errors=0,wraps_32=wraps32,wraps_64=wraps64,new_kvm_runs=0,native_raw=str(raw.relative_to(ROOT)/'native/execution.csv.gz'),bpf_raw=str(raw.relative_to(ROOT)/'candidate/execution.csv.gz')))
 with (HERE/'percpu-reused.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=output[0].keys());w.writeheader();w.writerows(output)
 a.out.mkdir(parents=True,exist_ok=True);(a.out/'percpu-readback.json.gz').write_bytes(gzip.compress(json.dumps(output,indent=2).encode()))
 (a.out/'review-percpu.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 print('Existing 1024 KVM pairs match; arithmetic and adjacent bytes rechecked; zero new guests')
if __name__=='__main__':main()
