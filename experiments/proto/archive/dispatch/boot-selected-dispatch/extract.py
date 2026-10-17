#!/usr/bin/env python3
"""Extract admission, same-sample timing differences and native comparisons."""
import argparse,csv,gzip,io,re,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));samples=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==35 and len(samples)==1085 and all(r['errors']=='0' for r in native+samples)
 expected={(int(r['targets']),int(r['selector'])):int(r['reference']) for r in native}
 assert len({expected[8,s] for s in range(8)})==8
 for r in samples:assert int(r['direct_result'])==int(r['switch_result'])==expected[int(r['targets']),int(r['selector'])]
 admission=[]
 for r in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  assert r['rc']=='0';log=read('compiled/'+r['program']+'.verifier')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  processed,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  r.update(processed=processed,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,raw=str(raw));admission.append(r)
 comparisons=[];summary=[]
 for n in range(2,9):
  medians=[]
  for selector in range(n):
   rows=[r for r in samples if int(r['targets'])==n and int(r['selector'])==selector];assert len(rows)==31
   direct=[(int(r['direct_cycles'])-int(r['baseline_cycles']))/4096 for r in rows]
   switch=[(int(r['switch_cycles'])-int(r['baseline_cycles']))/4096 for r in rows]
   delta=[(int(r['switch_cycles'])-int(r['direct_cycles']))/4096 for r in rows]
   ordered=sorted(delta);medians.append(statistics.median(delta))
   comparisons.append(dict(targets=n,selector=selector,samples=31,direct_cycles=statistics.median(direct),switch_cycles=statistics.median(switch),paired_added_cycles=statistics.median(delta),delta_quartile_1=ordered[7],delta_quartile_3=ordered[23],negative_direct=sum(v<0 for v in direct),negative_switch=sum(v<0 for v in switch),result=expected[n,selector],errors=0,raw=str(raw)))
  code=next(r for r in admission if r['program']==f'switch_{n}')
  summary.append(dict(targets=n,instructions=code['instructions'],jit_bytes=code['jit_bytes'],processed=code['processed'],states=code['total_states'],minimum_selector_median_added_cycles=min(medians),maximum_selector_median_added_cycles=max(medians),timed_pairs=n*31,timed_batches=n*62,errors=0,raw=str(raw)))
 for name,rows in [('admission.csv',admission),('measurements.csv',comparisons),('summary.csv',summary),('samples.csv',samples),('native.csv',native)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 print('15 admissions; 35 native cases / 1085 JIT pairs match, 8 distinguishable target results')
if __name__=='__main__':main()
