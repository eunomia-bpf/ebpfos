#!/usr/bin/env python3
"""Join existing small prototype extracts; no compiler or guest execution."""
import csv
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROTO=HERE.parent
SELECTED={
 'native_sched_clock':('scheduler','sched-clock-verified-steps'),
 'hrtimer_bases_first':('timekeeping','core-mask-unfold'),
 'ktime_get_coarse_real_ts64_mg':('timekeeping','coarse-clock-verified-steps'),
 'pcpu_chunk_refresh_hint':('allocator','percpu-hint-verified-steps'),
 'ftrace_lookup_ip':('list','ftrace-lookup-verified-steps'),
 '__radix_tree_lookup':('tree','radix-lookup-verified-steps'),
 'xas_load':('tree','xas-load-verified-steps'),
 'hash_contains_ip':('list','hash-contains-verified-steps'),
 '__lookup_mnt':('list','mount-lookup-verified-steps'),
}
def read(path):
 with path.open() as stream:return list(csv.DictReader(stream))
def main():
 priorities=read(PROTO/'integer-parser-verified-steps/priority.csv')
 rows=[]
 for priority in priorities:
  function=priority['function']
  if function not in SELECTED:continue
  area,name=SELECTED[function];directory=PROTO/name
  if name=='core-mask-unfold':
   baseline,*variants=read(directory/'admission.csv')
   for variant in variants:
    assert variant['admitted']=='1' and variant['named_body_safe']=='1' and variant['instruction_limit']=='1000000'
    executed=[r for r in read(directory/'differential.csv') if r['attempt']=='L1_execution' and r['variant']==variant['variant'] and r['pattern']!='TOTAL']
    assert len(executed)==16, {r['attempt'] for r in read(directory/'differential.csv')}
    assert all(r['mismatches']=='0' and r['test_run_errors']=='0' and r['controller_rc']=='0' for r in executed)
    rows.append(dict(area=area,function=function,rank=priority['rank'],compiled_callers=priority['compiled_callers'],wk_run=priority['wk_run'],transformation='unfold source-proved 32-bit mask bound',form=variant['variant'],baseline_rejection=baseline['first_failure'],processed=variant['processed'],limit=variant['instruction_limit'],comparisons=sum(int(r['completed_cases']) for r in executed),errors=0,evidence=str(directory.relative_to(PROTO)/'README.md'),raw='results/proto-core-mask-unfold-20261011',scope='stock admission; different L1 image execution'))
  else:
   measurements=read(directory/'measurements.csv');baseline=next(r for r in measurements if r['quantum']=='0')
   for variant in measurements:
    if variant['quantum']=='0':continue
    assert variant['load_rc']=='0' and variant['errors']=='0' and variant['limit']=='1000000'
    assert variant['independently_verified_step']=='1'
    rows.append(dict(area=area,function=function,rank=priority['rank'],compiled_callers=priority['compiled_callers'],wk_run=priority['wk_run'],transformation='return at source loop backedge',form=variant['quantum']+' calls per entry',baseline_rejection=baseline['rejection'],processed=variant['processed'],limit=variant['limit'],comparisons=variant['cases'],errors=variant['errors'],evidence=str(directory.relative_to(PROTO)/'README.md'),raw=variant['raw'],scope='diagnostic source accesses; separate native and JIT guests'))
 assert len(rows)==18
 with (HERE / 'core-readback.csv').open('w') as stream:
  writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print('18 retained measured forms / 9 selected functions; no new execution')
if __name__=='__main__':main()
