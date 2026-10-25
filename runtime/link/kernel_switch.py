"""Read optional cold entry-switch observations; never price ordinary calls."""
import statistics
from runtime.measure.measurement import rows,table


def report_kernel_switch(raw,out,plan):
 observations=[]
 for boot in sorted((raw/'kvm').iterdir()):
  path=boot/'server/switch-kernel-times.csv.gz'
  if not path.exists():continue
  for row in rows(path):
   assert row['clock']==plan.get('clock','CLOCK_MONOTONIC_RAW'),'mixed switch clock'
   row=dict(arm=boot.name,**row,switch_ns='',clock_pair_ns='')
   if row['observed']=='1':
    cb,ce,b,e=(int(row[k])for k in ['clock_begin_ns','clock_end_ns','begin_ns','end_ns'])
    assert 0<cb<=ce<=b<=e,'reversed switch clock bracket'
    assert row['requested_from']==row['from']and row['requested_to']==row['to'],'stale switch operands'
    row.update(switch_ns=e-b,clock_pair_ns=ce-cb)
   observations.append(row)
 if not observations:return []
 table(out,'measurement-kernel-switches',observations)
 costs=[]
 for arm in sorted({r['arm']for r in observations}):
  for operation in ['publish','restore','native_noop']:
   pop=[r for r in observations if r['arm']==arm and r['observed']=='1'and r['control_result']==r['kernel_result']=='0'and
        ('publish'if int(r['to'])else'restore'if int(r['from'])else'native_noop')==operation]
   for metric in ['switch_ns','clock_pair_ns']:
    values=[int(r[metric])for r in pop]
    if values:costs.append(dict(arm=arm,operation=operation,window=metric,samples=len(values),median_ns=statistics.median(values),min_ns=min(values),max_ns=max(values),clock=pop[0]['clock'],scope='instrumented cold entry-switch kfunc wall;includes preflight,drain and patching;not isolated global pause or binding cost'if metric=='switch_ns'else'adjacent kernel clock reads;reported separately,not subtracted'))
 table(out,'measurement-kernel-switch-costs',costs)
 return observations
