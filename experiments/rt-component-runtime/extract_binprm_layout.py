#!/usr/bin/env python3
"""Compare closed exec-record container migrations in separate KVM guests."""
import argparse,gzip,json,re,statistics,struct
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','regression','first-regression','wheel-regression','first-wheel-regression','counterexample'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--attempts',nargs='+',type=Path,required=True);a=p.parse_args()
 baseline=ROOT/'results/rt-binprm-component-20261014-02';wheel=ROOT/'results/rt-wheel-prepared-abort-20261013-01'
 checks=[];results=[];programs=[];verifier=[];contexts=[];timings=[];traces=[];attempts=[];pointers=[]
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv','entries.csv');wheel_streams=streams+('migrations.csv','arrivals.csv','arrival-verdict.csv','load-failures.csv','load-failure-verdict.csv','prepared-aborts.csv','prepared-abort-verdict.csv')
 def check(run,name,count,comparison):checks.append(dict(run=run.name,stream=name,rows=count,comparison=comparison,verdict='pass'))
 cohorts=((a.run,streams+('migrations.csv',),None),(a.regression,streams,baseline),(a.first_regression,streams,baseline),(a.wheel_regression,wheel_streams,wheel),(a.first_wheel_regression,wheel_streams,wheel),(a.counterexample,streams+('migrations.csv',),None))
 for run,names,previous in cohorts:
  for name in names:
   assert raw(run/'compiled',name) and raw(run/'native',name)==raw(run/'compiled',name),(run,name)
   if previous:assert raw(run/'compiled',name)==raw(previous/'compiled',name),(run,name)
   check(run,name,len(rows(run/'compiled',name)),'complete native/eBPF stream'+(' and retained preceding history' if previous else ''))
  contexts.append(dict(run=run.name,**json.loads(raw(run,'context.json'))))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0';verdict=rows(guest,'verdict.csv')[0];assert verdict['failures']=='0';results.append(dict(run=run.name,mode=mode,**verdict))
   data=rows(guest,'programs.csv');expected=17 if run in (a.wheel_regression,a.first_wheel_regression) else 9;assert len(data)==len({r['program_id'] for r in data})==expected and len({r['map_id'] for r in data})==(2 if run in (a.run,a.counterexample,a.wheel_regression,a.first_wheel_regression) else 1);programs.extend(dict(run=run.name,mode=mode,**r) for r in data)
   for name in ('timings.csv','ordinary.csv')+(('layout-timings.csv',) if run in (a.run,a.counterexample) else ()):timings.extend(dict(run=run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
   for log in sorted(guest.glob('*verifier.log.gz')):
    count=re.search(r'processed (\d+) insns \(limit (\d+)\)',gzip.decompress(log.read_bytes()).decode());assert count and count[2]=='1000000';verifier.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();traces.append(dict(run=run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='native BusyBox kernel activity; source component entry remains private'))
   if run in (a.run,a.counterexample):
    assert {k:int(v) for k,v in verdict.items()}==dict(loads=9,closes=9,publications=9,source_calls=160,held_calls=8,refusals=134,rollbacks=8,inverse_refusals=9,pointer_refusals=8,failures=0)
    records=rows(guest,'pointer-raw.csv');assert len(records)==8
    for r in records:
     assert r['result']=='-34' and r['pointer_present']=='1' and r['source_before']==r['source_after'] and r['target_before']==r['target_after']
     assert len(bytes.fromhex(r['source_before']))==408 and int.from_bytes(bytes.fromhex(r['source_before'])[96:104],'little')!=0
     pointers.append(dict(run=run.name,mode=mode,trial=r['trial'],result=r['result'],pointer_present=1,complete_source_unchanged=1,complete_inactive_unchanged=1,source_bytes=408,target_bytes=len(bytes.fromhex(r['target_before']))))
    check(run,'pointer-raw.csv',len(records),'per-guest complete source/inactive byte preservation; addresses retained raw')
 context=json.loads(raw(a.run,'context.json'));assert context['binprm'] and context['layout'] and not context['arrivals']
 migration=json.loads(raw(a.run,'migration.json'));assert migration['old_size']==408 and migration['new_size']==416 and migration['from']!=migration['to'] and migration['copied']==1 and migration['requires_null_pointers'] and migration['guarded_leaves']==28 and migration['inverse_requires_current_default']
 generated=raw(a.run,'generated.c');assert generated.count('return -34;')==19 and generated.count('target->state.have_execfd=source->state.have_execfd;')==2
 contracts=[dict(variant=v,**json.loads(raw(a.run,f'contract{v}.json'))) for v in (1,2)];versions=[json.loads(r['type_versions']) for r in contracts];assert versions[0]['rt_binprm_record']==migration['from'] and versions[1]['rt_binprm_record_v2']==migration['to'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 owned=rows(a.run/'compiled','ownership.csv');data=rows(a.run/'compiled','migrations.csv');effects=rows(a.run/'compiled','effects.csv');cases=rows(a.run/'compiled','cases.csv');entries=rows(a.run/'compiled','entries.csv')
 assert len(owned)==len(data)==119 and len(effects)==476 and len(cases)==160 and len(entries)==320
 offsets={name:int(value) for name,value in re.findall(r'SOURCE_OFFSET_linux_binprm_(\w+) = (\d+)',raw(a.run,'binprm_types.h'))};initial=bytes.fromhex(owned[0]['owned_storage']);assert len(initial)==408 and initial[40]==37 and any(initial[152:])
 def storage(r):
  expected=bytearray(initial)
  for name in ('argmin','p','argc','envc','stack_limit'):
   struct.pack_into('<i' if name in ('argc','envc') else '<Q',expected,offsets['rlim_stack' if name=='stack_limit' else name],int(r[name]))
  if r.get('event')!='initial':struct.pack_into('<Q',expected,offsets['rlim_stack']+8,(1<<64)-1)
  assert bytes.fromhex(r['owned_storage'])==expected,r
 for r in owned:storage(r)
 before=0x12345678;categories={}
 for r in cases:
  storage(r);assert r['before']==r['after']==r['variant'] and int(r['before_argmin'])==before
  p,limit,argc,envc=[int(r[k]) for k in ('p','stack_limit','argc','envc')];limit=max(min(6291456,limit//4),131072);reservation=(max(argc,1)+envc)*8
  reason='negative count' if argc<0 or envc<0 else 'pointer space' if limit<=reservation else 'low stack pointer' if p<limit-reservation else 'success';wanted=-7 if reason!='success' else 0;argmin=before if wanted else p-limit+reservation
  assert int(r['status'])==wanted and int(r['argmin'])==argmin;before=argmin;categories[reason]=categories.get(reason,0)+1
 assert len({(r['trial'],r['iteration']) for r in cases})==160
 for trial in range(8):
  e={r['event']:r for r in data if r['trial']==str(trial)};o={r['event']:r for r in owned if r['trial']==str(trial)};active='new_storage' if trial%2 else 'old_storage';target='old_storage' if trial%2 else 'new_storage'
  assert o['held_refuses']['holder0']=='1' and o['held_refuses']['closed']=='1'
  assert e['cancel_begin']['phase']=='1' and e['cancel_begin']['completed']=='0' and e['cancel_copied']['completed']=='1' and e['cancel_aborted']['phase']=='2' and e['cancel_aborted']['error']=='-125'
  assert e['cancel_begin'][active]==e['cancel_copied'][active]==e['cancel_aborted'][active]
  assert e['cancel_begin'][target]==('5a'*408 if trial%2 else 'a5'*416)
  for event in ('cancel_copied','failed_publication_copied','publication_copied','published'):
   r=e[event];assert bytes.fromhex(r['old_storage'])==bytes.fromhex(r['new_storage'])[8:] and r['new_reserved']=='0'
  resumed=next(r for r in cases if r['trial']==str(trial) and r['iteration']==str(3000+trial))
  for event in ('cancel_old_updated','partial_rollback','publication_copied','published'):assert o[event]['owned_storage']==resumed['owned_storage']
  assert e['partial_rollback']['phase']=='2' and e['partial_rollback']['error']=='-116' and e['publication_copied']['phase']=='1' and e['publication_copied']['completed']=='1'
  assert e['published']['phase']=='3' and e['published']['token']==e['publication_copied']['token'] and e['published']['selected']==o['published']['binding']==str(trial+2) and o['published']['closed']=='0'
  selected=[r for r in effects if r['trial']==str(trial) and r['event']=='published' and r['reference']==str((trial%2)^1)];assert len(selected)==2 and all(r['cell_owner']==r['cell_target']==str(trial+2) and r['cell_incarnation']==e['published']['token'] for r in selected)
  if trial%2:assert e['reverse_refused']['new_reserved']=='7' and e['reverse_refused']['completed']=='0' and e['reverse_refused']['old_storage']==e['reverse_aborted']['old_storage'] and e['reverse_refused']['new_storage']==e['reverse_aborted']['new_storage']
 assert owned[-1]['event']=='removed' and owned[-1]['binding']==owned[-1]['handle0']==owned[-1]['handle1']=='0'
 for i in range(0,len(entries),2):
  a0,z0=entries[i:i+2];assert a0['event']=='executing' and z0['event']=='returned' and a0['ticket']==z0['ticket'] and a0['code_version']==a0['binding'] and z0['code_version']=='0' and z0['holders']=='0'
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');old=retained_work_members(baseline,objects+('workload',));current=retained_work_members(a.run,objects+('workload',))
 for run,previous in ((a.regression,baseline),(a.first_regression,baseline),(a.wheel_regression,wheel),(a.first_wheel_regression,wheel)):
  source=retained_work_members(previous,objects+('workload',));fresh=retained_work_members(run,objects+('workload',))
  for name in objects:assert executable(source[name])==executable(fresh[name]);check(run,name,len(executable(source[name])),'unchanged preceding admitted executable')
  assert source['workload']==fresh['workload']==current['workload'];check(run,'workload',128,'unchanged BusyBox producer')
 prior=retained_work_members(a.counterexample,objects)
 for name in objects:assert executable(prior[name])==executable(current[name]);check(a.counterexample,name,len(executable(current[name])),'unchanged admitted executable after schema encoding correction')
 for name in streams+('migrations.csv',):assert raw(a.counterexample/'compiled',name)==raw(a.run/'compiled',name);check(a.counterexample,name,len(rows(a.run/'compiled',name)),'unchanged complete execution history after planned/actual BTF correction')
 bad=json.loads(raw(a.counterexample,'migration.json'));assert bad['from']!=migration['from'] and bad['to']!=migration['to']
 bad_versions=json.loads(json.loads(raw(a.counterexample,'contract1.json'))['type_versions']);assert bad_versions['rt_binprm_record']!=bad['from']
 for name in ('v1.o','v2.o'):assert executable(old[name])==executable(current[name]);check(a.run,name,len(executable(current[name])),'unchanged original Linux source executable')
 for name in ('source-input.bc','source.bc','linux-time-native-input.bc','linux-time-native.bc'):assert gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress((baseline/(name+'.gz')).read_bytes());check(a.run,name,1,'exact preceding selected source/native IR')
 for name in ('generated.c','migration.json','contract1.json','contract2.json'):assert raw(a.wheel_regression,name)==raw(wheel,name);check(a.wheel_regression,name,1,'unchanged preceding generated copy or BTF contract')
 for name,path in [('run_time.py',HERE/'run_time.py'),('binprm_component.c',HERE/'binprm_component.c'),('binprm_component.h',HERE/'binprm_component.h'),('binprm_layout_types.h',HERE/'binprm_layout_types.h'),('binprm_layout_schema.c',HERE/'binprm_layout_schema.c'),('binprm_layout_storage.c',HERE/'binprm_layout_storage.c'),('binprm_control.cpp',HERE/'binprm_control.cpp'),('binprm_layout_control.h',HERE/'binprm_layout_control.h'),('typed_migration.cpp',ROOT/'tools/componentizer/migrate/typed_migration.cpp'),('write_contract.cpp',ROOT/'tools/componentizer/idioms/write_contract.cpp'),('runtime_contract.cpp',ROOT/'tools/componentizer/component_link/runtime_contract.cpp')]:assert gzip.decompress((a.run/(name+'.gz')).read_bytes())==path.read_bytes(),name
 failed=retained_work_members(a.attempts[-1],objects)
 for name in objects:assert executable(failed[name])==executable(current[name]);check(a.attempts[-1],name,len(executable(current[name])),'unchanged emitted executable after C++ struct-tag repair')
 for run in a.attempts:
  assert raw(run,'failure.log') and not (run/'native').exists();attempts.append(dict(run=run.name,scope='host preparation; no KVM',diagnostic=next(r for r in raw(run,'failure.log').splitlines() if r.startswith('RuntimeError:'))))
 controls=rows(a.run,'storage-schema-controls.csv');assert len(controls)==4 and all(r['return_code']=='1' and r['output_created']=='False' and 'migration storage layout differs' in r['diagnostic'] for r in controls[:2]) and all(r['return_code']=='0' and r['unchanged_prior_contract']=='True' for r in controls[2:])
 output=dict(context=contexts,results=results,differential=checks,programs=programs,verifier=verifier,timings=timings,trace=traces,migration=[migration],attempts=attempts,cases=cases,ownership=owned,effects=effects,entries=entries,migrations=data,held=rows(a.run/'compiled','held.csv'),contracts=contracts,pointers=pointers,contract_controls=rows(a.run,'storage-schema-controls.csv'),coverage=[dict(category=k,calls=v) for k,v in categories.items()])
 for name,data in output.items():write(HERE/('binprm-layout-'+name+'.csv'),data)
 print(json.dumps(dict(comparisons=len(checks),calls_per_guest=160,categories=categories,medians_us={mode:{**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')},**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'layout-timings.csv'))/1000 for k in ('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns')},'ordinary_call_us':statistics.median(int(r['call_ns']) for r in rows(a.run/mode,'ordinary.csv'))/1000} for mode in ('native','compiled')}),indent=2))
if __name__=='__main__':main()
