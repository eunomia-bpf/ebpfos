#!/usr/bin/env python3
"""Extract four-CPU record migration and complete-entry switching in separate KVM guests."""
import argparse,csv,gzip,json,re,statistics,struct
from pathlib import Path
from extract_loaded_arrivals import raw,rows
from run_minmax import HERE,ROOT,retained_blob,retained_work_members

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--syntax-failure',type=Path,required=True);p.add_argument('--linkage-failure',type=Path,required=True);p.add_argument('--entry-failure',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--to',type=Path,default=HERE);p.add_argument('--contract-tests',type=Path);a=p.parse_args()
 def write(suffix,data):
  fields=list(dict.fromkeys(k for row in data for k in row));path=a.to/('entry-set-percpu-'+suffix+'.csv')
  with path.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(data)
  assert path.stat().st_size<=1000000,path
 results=[];context=[];programs=[];verifier=[];timings=[];measurements=[];trace=[]
 for run in (a.run,a.regression):
  percpu=run==a.run;runtime=not percpu;arrivals=True;layout=True;c=json.loads(raw(run,'context.json'));context.extend(dict(run=run.name,field=k,value=json.dumps(v,sort_keys=True)) for k,v in c.items())
  streams=('cases.csv','sets.csv','state.csv','verdict.csv','effects.csv','effect-verdict.csv')+(('migrations.csv','migration-verdict.csv') if layout else ())+(('arrivals.csv','arrival-verdict.csv','operations.csv') if arrivals else ())+(('runtime.csv','runtime-verdict.csv') if runtime else ())+(('cpu-calls.csv','percpu-verdict.csv') if percpu else ())
  for name in streams:assert raw(run/'native',name)==raw(run/'compiled',name),(run,name)
  for mode in ('native','compiled'):
   d=run/mode;v=rows(d,'verdict.csv')[0];e=rows(d,'effect-verdict.csv')[0];m=rows(d,'migration-verdict.csv')[0] if layout else {}
   assert raw(d,'control.rc').strip()==raw(d,'workload.rc').strip()=='0' and v['failures']=='0'
   assert [int(v[k]) for k in ('loaded_entries','closed_entries','rejected_second_entries','publications','source_calls','outer_calls','refusals','reused_failed_entry_fds')]==[26,26,8,9,304 if arrivals else 288,152 if arrivals else 144,88,8]
   assert [int(e[k]) for k in ('partial_rollbacks','inverse_refusals','removed_journals','repeated_removals','target_checks','residual_targets')]==[8,1,9,9,137,0]
   if layout:assert [int(m[k]) for k in ('cancelled_copies','reverse_refusals','stale_commands','publications','failures')]==[8,4,32,9,0]
   arrival_verdict=rows(d,'arrival-verdict.csv')[0] if arrivals else {}
   if arrivals:
    assert [int(arrival_verdict[k]) for k in ('accepted','completed','occupied_refusals','stale_entries','stale_completions','deferred','parked','failures')]==[152,152,608,150,300,8,16,0]
   results.append(dict(run=run.name,mode=mode,component='allocator',control_rc=0,workload_rc=0,**{**v,**e,**m,**arrival_verdict}))
   programs.extend(dict(run=run.name,mode=mode,**r) for r in rows(d,'programs.csv'))
   symbol='pcpu_block_update' if layout else 'vm_stat_account'
   for path in sorted(d.glob('entry-*.log.gz')):
    text=gzip.decompress(path.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);rejected='-rejected.' in path.name
    if rejected:
     reason="number of funcs in func_info doesn't match number of subprogs" if percpu else 'unknown opcode ff'
     assert reason in text
    else:assert count and symbol+"') is safe for any args" in text
    verifier.append(dict(run=run.name,mode=mode,object=path.name,verdict='rejected' if rejected else 'admitted',processed=count[1] if count else '',limit=count[2] if count else '',raw_log=str(path),reason=reason if rejected else 'original source body checked'))
   assert len(list(d.glob('entry-*-loaded-*.log.gz')))==26 and len(list(d.glob('entry-*-rejected.log.gz')))==8
   if mode=='compiled':
    count=re.search(r'processed (\d+) insns \(limit (\d+)\)',raw(d,'runtime-owner-verifier.log' if runtime else 'manager-verifier.log'));assert count and (runtime or rows(d,'manager-admission.csv')[0]['error']=='0')
    verifier.append(dict(run=run.name,mode=mode,object='independent runtime owner' if runtime else 'manager',verdict='admitted',processed=count[1],limit=count[2],raw_log=f'{d}/'+('runtime-owner-verifier.log.gz' if runtime else 'manager-verifier.log.gz'),reason='unchanged stock limits'))
   if layout:
    for name in ('timings.csv','copy-timings.csv'):
     records=rows(d,name)
     for field in records[0]:
      if field=='trial':continue
      values=[int(r[field]) for r in records if int(r[field])]
      timings.extend(dict(run=run.name,mode=mode,stream=name,measure=field,ordinal=i,nanoseconds=x) for i,x in enumerate(values))
      measurements.append(dict(run=run.name,mode=mode,stream=name,measure=field,samples=len(values),minimum=min(values),median=statistics.median(values),maximum=max(values),unit='ns'))
   text=raw(d,'workload.trace');target=raw(d,'trace-target').strip();assert target in (('pcpu_block_update','pcpu_alloc_noprof') if layout else ('vm_stat_account',))
   trace.append(dict(run=run.name,mode=mode,target=target,calls=len(re.findall(r': '+target+r'\b',text)),busybox_calls=len(re.findall(r'^\s*[^\n]*busybox[^\n]*: '+target+r'\b',text,re.M)),lost='LOST' in text))
 state=rows(a.run/'compiled','state.csv');assert len(state)==58
 for r in state:assert len(bytes.fromhex(r['complete_owned_storage'])) in (128,160)
 for trial in range(8):
  data={r['event']:r['complete_owned_storage'] for r in state if int(r['trial'])==trial}
  assert data['held_before_preparation']==data['failed_candidate_preserves_state']
  assert data['drained_state']==data['cancel_preserves_post_drain_state']==data['partial_publication_preserves_state']
 migrations=rows(a.run/'compiled','migrations.csv');assert len(migrations)==44
 for r in migrations:assert len(bytes.fromhex(r['old_storage']))==128 and len(bytes.fromhex(r['new_storage']))==160
 for trial in range(8):
  data={r['event']:r for r in migrations if int(r['trial'])==trial}
  for event in ('copied_before_cancel','copied_for_publication'):
   r=data[event];assert r['state']=='5' and r['loaded']=='2' and r['phase']=='1' and r['generation']==r['token'] and r['binding']==r['retiring'] and r['completed']==('1' if event=='copied_before_cancel' else '4') and r['expected']=='4'
   old=bytes.fromhex(r['old_storage']);new=bytes.fromhex(r['new_storage']);count=1 if event=='copied_before_cancel' else 4
   for cpu in range(count):assert new[cpu*40:cpu*40+8]==bytes(8) and new[cpu*40+8:(cpu+1)*40]==old[cpu*32:(cpu+1)*32]
  for event,error in (('cancelled_complete_set',-5),('partial_layout_publication_reversed',-116)):
   r=data[event];assert r['state']=='2' and r['loaded']=='2' and r['phase']=='2' and int(r['generation'])==int(r['token'])+1 and int(r['error'])==error and r['binding']==r['retiring'] and r['closed']=='1'
  r=data['published_complete_layout_set'];assert r['state']=='3' and r['loaded']=='2' and r['phase']=='3' and r['binding']==r['selected']==r['candidate'] and r['closed']=='0'
  if trial%2:
   r=data['inverse_refused_complete_set'];c=data['cancelled_complete_set'];assert r['phase']=='2' and r['state']=='2' and r['completed']=='3' and r['error']=='-34'
   assert bytes.fromhex(r['old_storage'])[96:]==bytes.fromhex(c['old_storage'])[96:]
   new=bytes.fromhex(r['new_storage']);previous=bytes.fromhex(c['new_storage']);assert new[120:128]==struct.pack('<Q',1) and new[:120]==previous[:120] and new[128:]==previous[128:]
   for cpu in range(3):assert bytes.fromhex(r['old_storage'])[cpu*32:(cpu+1)*32]==new[cpu*40+8:(cpu+1)*40]
 effects=rows(a.run/'compiled','effects.csv');assert len(effects)==36
 for r in effects:assert len(bytes.fromhex(r['complete_registration_storage']))==1216
 for trial in range(8):
  data={r['event']:r for r in effects if int(r['trial'])==trial};p=data['prepared_targets'];b=data['partial_publication_reversed'];s=data['superseded_removed_new_targets_live'];n=data['replacement_retained']
  assert b['state0']=='3' and b['applied0']=='0' and b['closed']=='1'
  assert all(p[k]==b[k] for k in ('owner0','target0','inc0','owner1','target1','inc1'))
  assert s['state1']=='4' and s['applied1']=='0' and all(s[k]==n[k] for k in ('owner0','target0','inc0','owner1','target1','inc1'))
  assert n['target0']==n['member0'] and n['target1']==n['member1'] and n['target0']!=n['target1'] and n['binding']==n['owner0']==n['owner1']
 assert all(effects[-1][k]=='0' for k in ('binding','target0','target1','member0','member1','state0','state1'))
 old=ROOT/'results/rt-entry-set-runtime-20261013-03';regression=[]
 for name in ('cases.csv','sets.csv','state.csv','verdict.csv','effects.csv','effect-verdict.csv','migrations.csv','migration-verdict.csv','arrivals.csv','arrival-verdict.csv','operations.csv','runtime.csv','runtime-verdict.csv'):
  assert raw(a.regression/'compiled',name)==raw(old/'compiled',name),name
  regression.append(dict(run=a.regression.name,stream=name,rows=len(rows(a.regression/'compiled',name)),native_compiled_equal=True,previous_run=old.name,complete_stream_equal=True))
 provider=ROOT/'results/rt-busybox-pcpu-20261012-03';restored=retained_work_members(a.run,('v1.o','v2.o'));metadata=[]
 for name in ('v1.o','v2.o'):
  assert restored[name]==gzip.decompress(retained_blob(provider,name+'.gz'))
  metadata.append(dict(object=name,run=a.run.name,source_run=provider.name,byte_identical=True,scope='original/admitted layout-specific provider'))
 schema=json.loads(raw(a.run,'migration.json'));write('schema',[dict(field=k,value=json.dumps(v,sort_keys=True)) for k,v in schema.items()])
 for suffix,name in (('cases','cases.csv'),('sets','sets.csv'),('state','state.csv'),('effects','effects.csv'),('migrations','migrations.csv')):write(suffix,rows(a.run/'compiled',name))
 for suffix,data in (('results',results),('context',context),('programs',programs),('verifier',verifier),('timings',timings),('measurements',measurements),('trace',trace),('metadata',metadata),('regression',regression)):write(suffix,data)
 arrival_states=rows(a.run/'compiled','arrivals.csv');operations=rows(a.run/'compiled','operations.csv')
 assert len(operations)==152 and len({r['operation'] for r in operations})==152
 assert [int(r['source_calls']) for r in operations]==list(range(2,305,2))
 assert all(len(bytes.fromhex(r['complete_returned_value']))==32 for r in operations)
 for r in arrival_states:
  assert r['operation']==r['expected_operation'] and r['first']==r['expected_first'] and r['second']==r['expected_second']
  blob=bytes.fromhex(r['complete_record']);assert len(blob)==48
  assert struct.unpack('<QQQQQI',blob[:44])==tuple(int(r[k]) for k in ('first','second','operation','acceptance','claimant','state'))
  if r['event']=='claimed_in_published_set':assert r['state']=='2' and r['holders']=='4' and r['slot_version']==r['binding'] and r['closed']=='0'
  if r['event']=='completed_once':assert r['state']=='3'
 for trial in range(8):
  subset=[r for r in arrival_states if int(r['trial'])==trial]
  first_input=[r for r in subset if int(r['operation'])&0xffffffff==1001+trial*3]
  waiting=[r for r in first_input if r['event'] in ('accepted','preserved_across_complete_loading','parked_with_old_call','preserved_during_reserved_copy','preserved_after_copy_cancel','preserved_after_publication_rollback','waiting_in_published_layout')]
  assert len(waiting)==7 and len({r['complete_record'] for r in waiting})==1
  second_input=[r for r in subset if int(r['operation'])&0xffffffff==1002+trial*3 and r['event'] in ('accepted','preserved_after_publication_rollback','waiting_in_published_layout','waiting_survives_all_old_closes')]
  assert len(second_input)==4 and len({r['complete_record'] for r in second_input})==1
  pending=next(r for r in first_input if r['event']=='new_pending_survives_all_old_closes');claimed=next(r for r in first_input if r['event']=='claimed_in_published_set')
  assert pending['state']=='2' and pending['holders']=='4' and pending['complete_record']==claimed['complete_record'] and pending['slot_incarnation']==claimed['slot_incarnation']
 assert {int(r['entry']) for r in operations}=={0,1} and {int(r['variant']) for r in operations}=={1,2}
 runtime_states=rows(a.regression/'compiled','runtime.csv');assert len(runtime_states)==34
 for trial in range(8):
  data={r['event']:r for r in runtime_states if int(r['trial'])==trial}
  blocked=data['saved_runtime_refuses' if trial%2 else 'held_runtime_refuses']
  assert blocked['closed']=='1' and blocked['holder0']==('2' if trial%2 else '1') and blocked['slot0']==blocked['binding']
  finished=data['saved_runtime_finished' if trial%2 else 'held_runtime_finished'];assert finished['closed']=='1' and finished['holder0']=='0'
  pending=data['replacement_runtime_pending'];closed=data['old_runtime_closed_new_live']
  assert pending['closed']=='0' and pending['holder1']=='4' and pending['slot1']==pending['binding']
  assert closed['binding']==pending['binding'] and closed['holder1']=='0' and closed['current']==pending['current']
  assert {closed['state0'],closed['state1']}=={'0','2'} and closed['binding']!=blocked['binding']
  assert all(len(bytes.fromhex(r['complete_control_state']))==len(bytes.fromhex(blocked['complete_control_state'])) for r in data.values())
 assert runtime_states[-1]['binding']=='0' and runtime_states[-1]['state0']==runtime_states[-1]['state1']=='0'
 for mode in ('native','compiled'):
  d=a.regression/mode;v=rows(d,'runtime-verdict.csv')[0]
  assert [int(v[k]) for k in ('loads','closes','publications','held_calls','saved_calls','refusals','failures')]==[9,9,9,4,4,64,0]
  results.append(dict(run=a.regression.name,mode=mode,component='whole runtime',**v))
  programs.extend(dict(run=a.regression.name,mode=mode,component='whole runtime',**r) for r in rows(d,'runtime-programs.csv'))
  for path in sorted(d.glob('runtime-[0-9]*.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert count and count[2]=='1000000'
   verifier.append(dict(run=a.regression.name,mode=mode,object=path.name,verdict='admitted',processed=count[1],limit=count[2],raw_log=str(path),reason='actual independently loaded runtime closure'))
  assert len(list(d.glob('runtime-[0-9]*.log.gz')))==9
  records=rows(d,'runtime-timings.csv')
  for field in ('prepare_ns','publish_ns','retire_ns'):
   values=[int(r[field]) for r in records];timings.extend(dict(run=a.regression.name,mode=mode,stream='runtime-timings.csv',measure=field,ordinal=i,nanoseconds=x) for i,x in enumerate(values))
   measurements.append(dict(run=a.regression.name,mode=mode,stream='runtime-timings.csv',measure=field,samples=len(values),minimum=min(values),median=statistics.median(values),maximum=max(values),unit='ns'))
 cpu_calls=rows(a.run/'compiled','cpu-calls.csv');assert len(cpu_calls)==152
 assert {int(r['actual_cpu']) for r in cpu_calls}=={0,1,2,3}
 for variant in (1,2):assert {int(r['actual_cpu']) for r in cpu_calls if int(r['variant'])==variant}=={0,1,2,3}
 assert [int(r['ordinal']) for r in cpu_calls]==list(range(1,153))
 for operation,call in zip(operations,cpu_calls):
  cpu=int(operation['operation'])>>32;width=32 if call['variant']=='1' else 40
  assert int(call['expected_cpu'])==int(call['actual_cpu'])==cpu and call['other_cpus_unchanged']=='1'
  before=bytes.fromhex(call['complete_before']);after=bytes.fromhex(call['complete_after']);assert len(before)==len(after)==width*4
  assert all(before[i*width:(i+1)*width]==after[i*width:(i+1)*width] for i in range(4) if i!=cpu)
  returned=bytes.fromhex(operation['complete_returned_value']);assert after[cpu*width+(8 if width==40 else 0):(cpu+1)*width]==returned
 for mode in ('native','compiled'):
  v=rows(a.run/mode,'percpu-verdict.csv')[0];assert [int(v[k]) for k in ('cpus','source_cpu_checks','partial_copy_refusals','copy_order_refusals','failures')]==[4,152,56,8,0]
  results.append(dict(run=a.run.name,mode=mode,component='per-CPU records',**v))
 assert not (a.syntax_failure/'native').exists() and 'expected' in raw(a.syntax_failure,'failure.log')
 assert not (a.linkage_failure/'native').exists() and 'cannot initialize' in raw(a.linkage_failure,'failure.log')
 failed=a.entry_failure/'native';assert raw(failed,'control.rc').strip()=='7' and raw(failed,'workload.rc').strip()=='143' and not (a.entry_failure/'compiled').exists()
 assert "bad call relo against 'rt_entry_a' in section 'syscall'" in raw(failed,'control.log')
 attempts=[dict(run=a.syntax_failure.name,mode='host',guest_executed=False,reason='preprocessor terminator shares line with closing brace; corrected conditional syntax'),dict(run=a.linkage_failure.name,mode='host',guest_executed=False,reason='controller saw BPF helpers instead of native C declarations; corrected shared header linkage'),dict(run=a.entry_failure.name,mode='native preparation',guest_executed=True,compiled_executed=False,control_rc=7,reason='non-inlined test root called another syscall root; use common private worker'),dict(run=a.run.name,mode='native+compiled',guest_executed=True,compiled_executed=True,control_rc=0,reason='all CPU-local calls and four-record epochs match')]
 metadata.append(dict(object='four-record CPU domain',run=a.run.name,scope='actual per-CPU maps, four pinned CPUs, complete record matrix; no general Linux per-CPU object discovery'))
 write('cpu-calls',cpu_calls);write('arrivals',arrival_states);write('operations',operations)
 write('metadata',metadata);write('attempts',attempts);write('runtime',runtime_states);write('results',results);write('programs',programs);write('verifier',verifier);write('timings',timings);write('measurements',measurements)
 print(json.dumps(dict(source_calls=304,accepted=len(operations),arrival_observations=len(arrival_states),full_objects=len(state),full_registrations=len(effects),migration_observations=len(migrations),verifier_records=len(verifier),measurements=measurements),indent=2))
if __name__=='__main__':main()
