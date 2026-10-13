#!/usr/bin/env python3
"""Extract complete-entry registration retirement and separate native/KVM evidence."""
import argparse,csv,gzip,json,re,statistics
from pathlib import Path
from extract_loaded_arrivals import raw,rows
from run_minmax import HERE,ROOT

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--unsafe',type=Path,required=True);p.add_argument('--failed-launch',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);a=p.parse_args()
 def write(suffix,data):
  fields=list(dict.fromkeys(k for row in data for k in row));path=a.to/('entry-set-effects-'+suffix+'.csv')
  with path.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(data)
  assert path.stat().st_size<=1000000,path
 results=[];context=[];programs=[];verifier=[];timings=[];measurements=[];trace=[];metadata=[]
 for run in (a.unsafe,a.run,a.regression):
  c=json.loads(raw(run,'context.json'));context.extend(dict(run=run.name,field=k,value=json.dumps(v,sort_keys=True)) for k,v in c.items())
  effects=run!=a.regression;expected='2' if run==a.unsafe else '0';expected_rc='12' if run==a.unsafe else '0'
  streams=('cases.csv','sets.csv','state.csv','verdict.csv')+(('effects.csv','effect-verdict.csv') if effects else ())
  for name in streams:assert raw(run/'native',name)==raw(run/'compiled',name),(run,name)
  for mode in ('native','compiled'):
   d=run/mode;v=rows(d,'verdict.csv')[0];assert v['failures']==expected
   assert raw(d,'control.rc').strip()==expected_rc and raw(d,'workload.rc').strip()=='0'
   assert [int(v[k]) for k in ('loaded_entries','closed_entries','rejected_second_entries','publications','source_calls','outer_calls','refusals','reused_failed_entry_fds')]==[26,26,8,9,288,144,88,8]
   extra=rows(d,'effect-verdict.csv')[0] if effects else {}
   results.append(dict(run=run.name,mode=mode,control_rc=expected_rc,workload_rc=0,**v,**extra))
   if effects:assert [int(extra[k]) for k in ('partial_rollbacks','inverse_refusals','removed_journals','repeated_removals','target_checks','residual_targets')]==[8,1,8 if run==a.unsafe else 9,8 if run==a.unsafe else 9,137,int(expected)]
   programs.extend(dict(run=run.name,mode=mode,**r) for r in rows(d,'programs.csv'))
   for path in sorted(d.glob('entry-*.log.gz')):
    text=gzip.decompress(path.read_bytes()).decode();m=re.search(r'processed (\d+) insns \(limit (\d+)\)',text)
    rejected='-rejected.' in path.name
    if rejected:assert 'unknown opcode ff' in text
    else:assert m and "vm_stat_account') is safe for any args" in text
    verifier.append(dict(run=run.name,mode=mode,object=path.name,verdict='rejected' if rejected else 'admitted',processed=m[1] if m else '',limit=m[2] if m else '',raw_log=str(path),reason='unknown opcode ff' if rejected else 'original source body checked'))
   assert len(list(d.glob('entry-*-loaded-*.log.gz')))==26 and len(list(d.glob('entry-*-rejected.log.gz')))==8
   if mode=='compiled':
    m=re.search(r'processed (\d+) insns \(limit (\d+)\)',raw(d,'manager-verifier.log'));assert m and rows(d,'manager-admission.csv')[0]['error']=='0'
    verifier.append(dict(run=run.name,mode=mode,object='manager',verdict='admitted',processed=m[1],limit=m[2],raw_log=f'{d}/manager-verifier.log.gz',reason='unchanged stock limits'))
   if run==a.run:
    for field in ('failed_preparation_ns','complete_preparation_ns','publication_ns','closed_to_publication_ns','retirement_ns','ordinary_entry_ns'):
     values=[int(r[field]) for r in rows(d,'timings.csv') if int(r[field])]
     timings.extend(dict(run=run.name,mode=mode,measure=field,ordinal=i,nanoseconds=x) for i,x in enumerate(values))
     measurements.append(dict(run=run.name,mode=mode,measure=field,samples=len(values),minimum=min(values),median=statistics.median(values),maximum=max(values),unit='ns'))
   text=raw(d,'workload.trace');target=raw(d,'trace-target').strip();assert target=='vm_stat_account'
   trace.append(dict(run=run.name,mode=mode,target=target,calls=len(re.findall(r': '+target+r'\b',text)),busybox_calls=len(re.findall(r'^\s*[^\n]*busybox[^\n]*: '+target+r'\b',text,re.M)),lost='LOST' in text))
 old=ROOT/'results/rt-entry-set-20261013-06'
 def object_bytes(run,name):return gzip.decompress((run/(name+'.gz')).read_bytes())
 for name in ('manager.o','component1.o','component2.o'):
  assert object_bytes(a.unsafe,name)==object_bytes(a.run,name),name
  if name!='manager.o':assert object_bytes(a.run,name)==object_bytes(old,name)
  metadata.append(dict(object=name,unsafe_run=a.unsafe.name,repaired_run=a.run.name,byte_identical=True,previous_run=old.name if name!='manager.o' else '',previous_byte_identical=True if name!='manager.o' else 'not compared'))
 assert raw(a.unsafe/'compiled','cases.csv')==raw(a.run/'compiled','cases.csv')==raw(old/'compiled','cases.csv')
 assert raw(a.unsafe/'compiled','state.csv')==raw(a.run/'compiled','state.csv')
 state=rows(a.run/'compiled','state.csv');assert len(state)==50
 for r in state:assert len(bytes.fromhex(r['complete_mm_storage']))==1216
 for trial in range(8):
  data={r['event']:r['complete_mm_storage'] for r in state if int(r['trial'])==trial}
  assert data['held_before_preparation']==data['failed_candidate_preserves_state']==data['drained_state']==data['partial_publication_preserves_state']
  baseline={r['event']:r['complete_mm_storage'] for r in rows(old/'compiled','state.csv') if int(r['trial'])==trial}
  assert all(data[k]==v for k,v in baseline.items())
 effects=rows(a.run/'compiled','effects.csv');assert len(effects)==36
 for r in effects:assert len(bytes.fromhex(r['complete_registration_storage']))==1216
 for trial in range(8):
  data={r['event']:r for r in effects if int(r['trial'])==trial};prepared=data['prepared_targets'];rollback=data['partial_publication_reversed'];removed=data['superseded_removed_new_targets_live'];retained=data['replacement_retained']
  assert int(rollback['closed'])==1 and int(rollback['state0'])==3 and int(rollback['applied0'])==0
  assert all(prepared[k]==rollback[k] for k in ('owner0','target0','inc0','owner1','target1','inc1'))
  assert int(removed['state1'])==4 and int(removed['applied1'])==0
  assert all(removed[k]==retained[k] for k in ('owner0','target0','inc0','owner1','target1','inc1'))
  assert all(retained['binding']==retained[k] for k in ('owner0','owner1','active'))
  assert retained['target0']==retained['member0'] and retained['target1']==retained['member1'] and retained['target0']!=retained['target1']
 for run in (a.unsafe,a.run):
  data={r['event']:r for r in rows(run/'compiled','effects.csv') if r['trial']=='8'}
  refused=data['inverse_refused_all_descriptors_live'];assert int(refused['closed'])==1 and int(refused['state1'])==2 and int(refused['applied1'])==2 and refused['binding']==refused['active']
  final=data['all_descriptors_closed'];assert final['binding']==final['member0']==final['member1']=='0'
  if run==a.unsafe:assert final['target0']=='42' and final['target1']=='43' and final['state1']=='2'
  else:
   before=data['current_unregistered_before_close'];assert before['target0']==before['target1']=='0' and before['state1']=='4' and int(before['member0']) and int(before['member1'])
   assert final['target0']==final['target1']==final['state1']=='0'
 regression=[]
 for name in ('cases.csv','sets.csv','state.csv','verdict.csv'):
  assert raw(a.regression/'compiled',name)==raw(old/'compiled',name)
  regression.append(dict(run=a.regression.name,stream=name,rows=len(rows(a.regression/'compiled',name)),native_compiled_equal=True,previous_run=old.name,complete_stream_equal=True))
 for suffix,name in (('cases','cases.csv'),('sets','sets.csv'),('state','state.csv'),('effects','effects.csv')):write(suffix,rows(a.run/'compiled',name))
 write('counterexample',rows(a.unsafe/'compiled','effects.csv'))
 failed=a.failed_launch/'native';assert raw(failed,'control.rc').strip()=='12' and raw(failed,'workload.rc').strip()=='143';assert rows(failed,'verdict.csv')[0]['failures']=='2'
 write('diagnostics',[dict(run=a.failed_launch.name,mode='native',control_rc=12,workload_rc=143,failures=2,compiled_guest='not run',reason='expected negative controller exit triggered producer cleanup; corrected launch waits for BusyBox')])
 for suffix,data in (('results',results),('context',context),('programs',programs),('verifier',verifier),('timings',timings),('measurements',measurements),('trace',trace),('metadata',metadata),('regression',regression)):write(suffix,data)
 print(json.dumps(dict(source_calls=288,full_mm_observations=len(state),full_registration_observations=len(effects),verifier_records=len(verifier),measurements=measurements),indent=2))
if __name__=='__main__':main()
