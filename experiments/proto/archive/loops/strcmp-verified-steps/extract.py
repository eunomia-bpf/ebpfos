#!/usr/bin/env python3
"""Read the selected string comparison's retained KVM tables."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==374 and len(cases)==748
 assert all(int(r['errors'])==0 for r in native)
 assert all(int(v)==0 for r in cases for k,v in r.items() if k.endswith('_errors'))
 for r in cases:assert r['result']==native[int(r['id'])]['result']
 rows=[]
 for r in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  selected=[c for c in cases if int(c['quantum'])==q]
  rows.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],record_bytes=int(r['record_slots'])*8,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independent_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),errors=0,rejection='infinite loop at insn 20' if not q else '',raw=str(raw)))
 for n,data in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native)]:
  with (HERE/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys());w.writeheader();w.writerows(data)
 print('374 native / 748 JIT comparisons, zero errors')
if __name__=='__main__':main()
