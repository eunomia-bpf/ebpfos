#!/usr/bin/env python3
"""Extract rejected timer-wheel component loads and retained BusyBox input in KVM."""
import argparse,gzip,json,re,statistics,struct
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','regression'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();baseline=ROOT/'results/rt-wheel-arrivals-20261013-01'
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv','entries.csv','migrations.csv','arrivals.csv','arrival-verdict.csv')
 checks=[];results=[];programs=[];verifier=[];timings=[];contexts=[];traces=[]
 def check(run,name,count,comparison):checks.append(dict(run=run.name,stream=name,rows=count,comparison=comparison,verdict='pass'))
 for name in streams+('load-failures.csv','load-failure-verdict.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name) and raw(a.run/'compiled',name),name
  check(a.run,name,len(rows(a.run/'compiled',name)),'complete native/eBPF stream')
 for name in streams:
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name),name
  check(a.regression,name,len(rows(a.regression/'compiled',name)),'complete fresh preceding arrival native/eBPF and retained stream')
 for name in streams[:7]+streams[8:]:
  assert raw(a.run/'compiled',name)==raw(baseline/'compiled',name),name
  check(a.run,name,len(rows(a.run/'compiled',name)),'complete lifecycle unchanged after failed loads')
 arrivals=rows(a.run/'compiled','arrivals.csv');previous=rows(baseline/'compiled','arrivals.csv')
 assert len(arrivals)==223 and [r for r in arrivals if r['event']!='load_retry_preserves_input']==previous
 check(a.run,'arrivals.csv',215,'complete preceding input history retained plus eight explicit load-retry observations')
 failures=rows(a.run/'compiled','load-failures.csv');assert len(failures)==32
 for trial in range(8):
  group=[r for r in failures if r['trial']==str(trial)];assert [r['event'] for r in group]==['before_rejected_load','rejected_load_preserves_old_call_and_input','exact_instruction_restored','valid_retry_loaded']
  before,rejected,restored,retry=group
  assert rejected['result']==str(-13 if trial%2 else -22)
  assert all(r['complete_control_state']==before['complete_control_state'] for r in (rejected,restored))
  assert all(r['candidate_handle']==r['candidate_state']=='0' for r in (before,rejected,restored))
  assert all(r['binding']==str(trial+1) and r['closed']==r['holder']=='1' for r in group)
  accepted=next(r for r in arrivals if r['trial']==str(trial) and r['event']=='accepted_busybox_request_while_closed')
  assert all(r['input_storage']==accepted['input_storage'] and r['old_storage']==before['old_storage'] and r['new_storage']==before['new_storage'] for r in group)
  assert retry['candidate_handle']==retry['next_handle']==str(trial+2) and retry['candidate_state']=='1' and int(retry['next_handle'])==int(before['next_handle'])+1
  retained=next(r for r in arrivals if r['trial']==str(trial) and r['event']=='load_retry_preserves_input')
  assert retained['input_storage']==accepted['input_storage'] and retained['slot_holder']==retained['claimant']==retained['target']=='0'
 cases=rows(a.run/'compiled','cases.csv');assert len(cases)==160
 assert sorted(int(r['iteration']) for r in cases if 1<=int(r['iteration'])<=128)==list(range(1,129))
 assert len({(r['trial'],r['iteration']) for r in cases})==160 and all(r['bucket_expiry']==r['owned_bucket_expiry'] and r['index']==r['owned_index'] and r['before']==r['after']==r['variant'] and 0<=int(r['index'])<576 for r in cases)
 assert {int(r['index'])//64 for r in cases}==set(range(9))
 for run in (a.run,a.regression):
  context=json.loads(raw(run,'context.json'));assert context['wheel'] and context['source_symbol']=='calc_wheel_index' and context['effects'] and context['layout'] and context['arrivals']
  assert context.get('load_failure',False)==(run==a.run);contexts.append(dict(run=run.name,**context))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   for name in ('verdict.csv','arrival-verdict.csv')+(('load-failure-verdict.csv',) if run==a.run else ()):
    verdict=rows(guest,name)[0];assert verdict['failures']=='0';results.append(dict(run=run.name,mode=mode,stream=name,**verdict))
   assert {k:int(v) for k,v in rows(guest,'verdict.csv')[0].items()}==dict(loads=9,closes=9,publications=9,source_calls=160,held_calls=8,refusals=237,rollbacks=8,inverse_refusals=9,failures=0)
   assert {k:int(v) for k,v in rows(guest,'arrival-verdict.csv')[0].items()}==dict(accepted=8,deferred=8,completed=8,source_calls=8,acknowledged=8,failures=0)
   if run==a.run:assert rows(guest,'load-failure-verdict.csv')[0]['rejected_loads']=='8'
   data=rows(guest,'programs.csv');assert len(data)==9 and len({r['program_id'] for r in data})==9 and len({r['map_id'] for r in data})==2 and all(int(r['slots']) in (206,208) and r['functions']=='4' for r in data)
   programs.extend(dict(run=run.name,mode=mode,**r) for r in data)
   for name in ('timings.csv','ordinary.csv','layout-timings.csv')+(('load-failure-timings.csv',) if run==a.run else ()):
    timings.extend(dict(run=run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
   rejected_logs=list(guest.glob('rejected-*-verifier.log.gz'));assert len(rejected_logs)==(8 if run==a.run else 0)
   for log in sorted(guest.glob('*verifier.log.gz')):
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text)
    is_rejected=log.name.startswith('rejected-');diagnostic=''
    if is_rejected:
     trial=int(log.name.split('-')[1]);diagnostic='R9 !read_ok' if trial%2 else 'unknown opcode ff';assert diagnostic in text,(log.name,text)
     if count:assert count[1]==str(trial%2)
    else:assert count
    if count:assert count[2]=='1000000'
    verifier.append(dict(run=run.name,mode=mode,program=log.name,result='rejected' if is_rejected else 'admitted',processed=count[1] if count else '',limit=count[2] if count else '',diagnostic=diagnostic,kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();traces.append(dict(run=run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='native kernel BusyBox activity; private component requests are separate'))
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');final=retained_work_members(a.run,objects+('workload',));prior=retained_work_members(baseline,objects+('workload',));regression=retained_work_members(a.regression,objects+('workload',))
 for run,files in ((a.run,final),(a.regression,regression)):
  for name in objects:
   assert executable(files[name])==executable(prior[name]);check(run,name,len(executable(files[name])),'unchanged admitted runtime/source/component executable')
  for name in ('generated.c','migration.json','contract1.json','contract2.json'):
   assert raw(run,name)==raw(baseline,name);check(run,name,1,'unchanged generated migration/BTF contract')
  for name in ('source.bc','linux-time-native.bc'):
   assert gzip.decompress((run/(name+'.gz')).read_bytes())==gzip.decompress((baseline/(name+'.gz')).read_bytes())
   check(run,name,1,'exact selected original and prepared IR retained')
 assert final['workload']==prior['workload']==regression['workload'];check(a.run,'workload',128,'byte-identical BusyBox producer')
 for r in arrivals:
  assert bytes.fromhex(r['input_storage'])==struct.pack('<QQQQQI4x',int(r['first']),int(r['second']),int(r['operation']),int(r['acceptance']),int(r['claimant']),int(r['input_state']))
 migrations=rows(a.run/'compiled','migrations.csv')
 for r in migrations:
  assert bytes.fromhex(r['old_storage'])==struct.pack('<Qq',int(r['old_bucket_expiry']),int(r['old_index'])) and bytes.fromhex(r['new_storage'])==struct.pack('<QQq',int(r['new_reserved']),int(r['new_bucket_expiry']),int(r['new_index']))
 for trial in range(8):
  cohort=[r for r in arrivals if r['trial']==str(trial)];e={r['event']:r for r in cohort};accepted=e['accepted_busybox_request_while_closed'];done=e['busybox_input_completed_once'];new=e['same_busybox_input_selects_new_layout']
  assert accepted['operation']==str((trial+1)*16) and accepted['input_state']=='1' and accepted['claimant']=='0' and accepted['closed']=='1'
  assert new['target']==new['binding']==str(trial+2) and new['claimant']==new['slot_ticket'] and done['input_state']=='3' and done['slot_holder']==done['slot_version']=='0'
  assert done['source_calls']==str(trial+1) and e['busybox_request_acknowledged']['input_storage']==done['input_storage']
  for r in cohort:assert all(r[k]==accepted[k] for k in ('first','second','operation','acceptance'))
  source=next(r for r in cases if r['iteration']==str((trial+1)*16));assert source['expires']==accepted['first'] and source['clock']==accepted['second'] and source['bucket_expiry']==done['bucket_expiry'] and source['index']==done['index']
  m={r['event']:r for r in migrations if r['trial']==str(trial)};assert new['registration']==m['published']['token']
 output=dict(context=contexts,results=results,differential=checks,programs=programs,verifier=verifier,timings=timings,trace=traces,cases=cases,ownership=rows(a.run/'compiled','ownership.csv'),migrations=rows(a.run/'compiled','migrations.csv'),effects=rows(a.run/'compiled','effects.csv'),entries=rows(a.run/'compiled','entries.csv'),arrivals=arrivals,failures=failures)
 for name,data in output.items():write(HERE/('wheel-load-failure-'+name+'.csv'),data)
 medians={}
 for mode in ('native','compiled'):
  medians[mode]={k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')}
  for stream,key in (('layout-timings.csv','publish_copy_ns'),('layout-timings.csv','closed_to_publication_ns'),('ordinary.csv','call_ns'),('load-failure-timings.csv','rejected_load_ns')):medians[mode][key]=statistics.median(int(r[key]) for r in rows(a.run/mode,stream))/1000
 print(json.dumps(dict(comparisons=len(checks),calls_per_guest=160,rejections_per_guest=8,medians_us=medians),indent=2))
if __name__=='__main__':main()
