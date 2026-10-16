#!/usr/bin/env python3
"""Report scoped on-demand bindings and retain unknown timing/differentials."""
import argparse,csv,gzip,io,json
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def packed(name):return gzip.decompress((a.run/name).read_bytes()).decode()
 def csvrows(name):return list(csv.DictReader(io.StringIO(packed(name))))
 def write(name,rows):
  assert rows
  with(a.out/name).open('w',newline='')as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
  assert(a.out/name).stat().st_size<=1000000
 prepared=json.loads(packed('units/functions.json.gz'));loads={x['function']:x for x in csvrows('full-compiled/functions.csv.gz')};links={x['function']:x for x in csvrows('full-compiled/linked.csv.gz')};rows=[]
 for x in prepared:
  load=loads.get(x['function']);linked=links.get(x['function'],{}).get('linked')=='1'
  reason=x.get('reason','')
  if x.get('stage')=='emit'and not reason:reason='empty native-entry selection (StopIteration in initial producer)'
  rows.append(dict(module=x['module'],function=x['function'],emitted=x['status']=='emitted',first_load_rc=load['load_first']if load else'',second_load_rc=load['load_second']if load else'',cold_link_rc=load['cold_link']if load and load['load_first']=='0'and load['load_second']=='0'else'',linked_in_place=linked,remains_native=not linked,preparation_stage=x.get('stage',''),preparation_reason=reason,per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns='',cost_status='no new timing study',entry_jump_instructions=1 if linked else'',entry_jump_bytes=5 if linked else''))
 assert len(rows)==234 and sum(x['emitted']for x in rows)==138 and sum(x['linked_in_place']for x in rows)==135
 write('functions.csv',rows)
 arms=[];journals=[]
 for label in ['trial-compiled','full-native','full-compiled','full-failure']:
  summary=json.loads(packed(label+'/summary.json.gz'));rc=int(packed(label+'/controller.rc.gz'));assert rc==0 and summary['errors']==0
  if label=='full-failure':assert summary['injected_failure']and not summary['workload_ok']
  else:assert summary['workload_ok']
  arms.append(dict(arm=label,**summary))
  for record in csvrows(label+'/journal.csv.gz'):journals.append(dict(arm=label,**record))
 for label in ['trial-compiled','full-compiled','full-failure']:
  journal=[x for x in journals if x['arm']==label];bad=next(x for x in journal if x['step']=='invalid-wave');assert int(bad['result'])<0 and bad['active_version']=='-1'and bad['descriptor']=='-1'
  for step,state in [('link-new-symbols','1'),('update-wave','2'),('close-wave','-1')]:
   row=next(x for x in journal if x['step']==step);assert row['result']=='0'and row['active_version']==state
  assert sum(x['step'].startswith('code-')for x in journal)==3*(2 if label=='trial-compiled' else 135)
  rollback=next(x for x in journal if x['step']==('workload-failure-rollback'if label=='full-failure'else'restore-native'));assert rollback['result']=='0'and rollback['active_version']=='0'
 assert packed('full-native/workload.log.gz')==packed('full-compiled/workload.log.gz')
 legacy=csvrows('legacy-prepare/journal.csv.gz');assert int(packed('legacy-prepare/controller.rc.gz'))==0
 assert legacy[-1]['step']=='close-prepared-set'and legacy[-1]['result']=='0'and legacy[-1]['active_version']=='-1'
 write('legacy-prepare.csv',legacy)
 write('arms.csv',arms);write('journals.csv',journals)
 write('modules.csv',[dict(module='kernel/sched',retained_source_artifacts=234,emitted_independent_objects=138,verified_and_linked_in_place=135,load_refused=3,other_preparation_refused=96,per_function_differentials_measured=0,new_timing_samples=0)])
 for label in ['stream','cli']:
  controls=json.loads(packed(label+'-controls.json.gz'));assert all(x['unchanged']for x in controls);write(label+'-controls.csv',controls)
 write('unresolved-loads.csv',[dict(module=x['module'],function=x['function'],first_rc=x['load_first'],second_rc=x['load_second'],stage='native replacement-context admission')for x in loads.values()if x['eligible']=='0'])
if __name__=='__main__':main()
