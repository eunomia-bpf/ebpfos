#!/usr/bin/env python3
"""Compare complete wheel migration histories from separate native/eBPF KVM guests."""
import argparse,gzip,json,re,statistics,struct
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','regression'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--first',type=Path);p.add_argument('--first-regression',type=Path);p.add_argument('--attempts',nargs='*',type=Path,default=[]);a=p.parse_args()
 baseline=ROOT/'results/rt-wheel-component-20261013-04'
 checks=[];results=[];programs=[];verifier=[];contexts=[];timings=[];traces=[];attempts=[]
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv','entries.csv')
 def check(run,name,count,comparison):checks.append(dict(run=run.name,stream=name,rows=count,comparison=comparison,verdict='pass'))
 for name in streams+('migrations.csv',):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name) and raw(a.run/'compiled',name);check(a.run,name,len(rows(a.run/'compiled',name)),'complete native/eBPF stream')
 for name in streams:
  assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name);check(a.regression,name,len(rows(a.regression/'compiled',name)),'fresh preceding wheel native/eBPF and retained stream')
 for run in (a.run,a.regression,*([a.first] if a.first else []),*([a.first_regression] if a.first_regression else [])):
  context=json.loads(raw(run,'context.json'));assert context['wheel'] and context['source_symbol']=='calc_wheel_index';contexts.append(dict(run=run.name,**context))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   verdict=rows(guest,'verdict.csv')[0];assert verdict['failures']=='0';results.append(dict(run=run.name,mode=mode,**verdict))
   expected=dict(loads=9,closes=9,publications=9,source_calls=160,held_calls=8,refusals=126,rollbacks=8,inverse_refusals=9,failures=0) if run in (a.run,a.first) else dict(loads=9,closes=9,publications=9,source_calls=144,held_calls=8,refusals=49,rollbacks=8,failures=0)
   assert {k:int(v) for k,v in verdict.items()}==expected
   data=rows(guest,'programs.csv');assert len(data)==len({r['program_id'] for r in data})==9 and len({r['map_id'] for r in data})==(2 if run in (a.run,a.first) else 1);programs.extend(dict(run=run.name,mode=mode,**r) for r in data)
   for name in ('timings.csv','ordinary.csv')+(('layout-timings.csv',) if run in (a.run,a.first) else ()):
    timings.extend(dict(run=run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
   assert len(list(guest.glob('component-*-verifier.log.gz')))==9
   for log in sorted(guest.glob('*verifier.log.gz')):
    count=re.search(r'processed (\d+) insns \(limit (\d+)\)',gzip.decompress(log.read_bytes()).decode());assert count and count[2]=='1000000';verifier.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();traces.append(dict(run=run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='native kernel BusyBox activity; component entries remain private'))
 context=json.loads(raw(a.run,'context.json'));assert context['layout'] and context['effects'] and not context['arrivals']
 migration=json.loads(raw(a.run,'migration.json'));assert migration['old_type']=='rt_wheel_record' and migration['new_type']=='rt_wheel_record_v2' and migration['old_size']==16 and migration['new_size']==24 and migration['from']!=migration['to'] and migration['copied']==2 and migration['converted_leaves']==0 and migration['added']=='reserved' and migration['default']=='0' and migration['inverse_requires_current_default']
 generated=raw(a.run,'generated.c');assert 'bucket_expiry)==0' in generated and 'bucket_expiry)==8' in generated and 'index)==8' in generated and 'index)==16' in generated and generated.index('source->reserved!=0ULL')<generated.rindex('__builtin_memset')
 contracts=[dict(variant=v,**json.loads(raw(a.run,f'contract{v}.json'))) for v in (1,2)]
 versions=[json.loads(r['type_versions']) for r in contracts]
 assert versions[0]['rt_wheel_record']==migration['from'] and versions[1]['rt_wheel_record_v2']==migration['to']
 assert versions[0]['rt_wheel_request']==versions[1]['rt_wheel_request'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 cases=rows(a.run/'compiled','cases.csv');assert len(cases)==160 and len({(r['trial'],r['iteration']) for r in cases})==160
 assert all(r['before']==r['after']==r['variant'] and r['bucket_expiry']==r['owned_bucket_expiry'] and r['index']==r['owned_index'] and 0<=int(r['index'])<576 for r in cases)
 common=[r for r in cases if int(r['iteration'])<2000];assert common==rows(baseline/'compiled','cases.csv');check(a.run,'cases.csv',len(common),'unchanged original ordinary, held and new-version calls')
 assert {int(r['index'])//64 for r in cases}==set(range(9))
 owned=rows(a.run/'compiled','ownership.csv');data=rows(a.run/'compiled','migrations.csv');effects=rows(a.run/'compiled','effects.csv');assert len(owned)==len(data)==111 and len(effects)==444
 for r in data:
  assert bytes.fromhex(r['old_storage'])==struct.pack('<Qq',int(r['old_bucket_expiry']),int(r['old_index'])) and bytes.fromhex(r['new_storage'])==struct.pack('<QQq',int(r['new_reserved']),int(r['new_bucket_expiry']),int(r['new_index']))
 for trial in range(8):
  e={r['event']:r for r in data if r['trial']==str(trial)};o={r['event']:r for r in owned if r['trial']==str(trial)};old=str(trial+1);new=str(trial+2);candidate=(trial%2)^1
  assert o['held_refuses']['holder0']=='1' and o['held_refuses']['closed']=='1' and o['held_refuses']['binding']==old
  for event in ('cancel_begin','cancel_copied','cancel_aborted','partial_rollback','publication_copied'):
   assert o[event]['binding']==old and o[event]['closed']=='1' and o[event]['holder0']==o[event]['holder1']=='0'
  assert e['cancel_begin']['phase']=='1' and e['cancel_begin']['completed']=='0' and e['cancel_begin']['expected']=='1'
  assert e['cancel_copied']['phase']=='1' and e['cancel_copied']['completed']=='1' and e['cancel_aborted']['phase']=='2' and e['cancel_aborted']['error']=='-125'
  active='new_storage' if trial%2 else 'old_storage';target='old_storage' if trial%2 else 'new_storage'
  assert e['cancel_begin'][active]==e['cancel_copied'][active]==e['cancel_aborted'][active]
  assert e['cancel_begin'][target]==('a5'*24 if candidate else '5a'*16)
  for event in ('cancel_copied','failed_publication_copied','publication_copied','published'):
   r=e[event];assert r['old_bucket_expiry']==r['new_bucket_expiry'] and r['old_index']==r['new_index'] and r['new_reserved']=='0'
  # Resume actually runs source code, then retry must copy its current result.
  resumed=next(r for r in cases if r['trial']==str(trial) and int(r['iteration'])==3000+trial)
  for event in ('cancel_old_updated','partial_rollback','publication_copied','published'):
   assert o[event]['bucket_expiry']==resumed['bucket_expiry'] and o[event]['index']==resumed['index']
  assert e['partial_rollback']['phase']=='2' and e['partial_rollback']['error']=='-116' and e['publication_copied']['phase']=='1' and e['publication_copied']['completed']=='1'
  assert e['published']['phase']=='3' and e['published']['error']=='0' and e['published']['selected']==new and o['published']['binding']==new and o['published']['closed']=='0'
  assert e['published']['token']==e['publication_copied']['token'] and int(e['published']['token'])%2==1
  published=[r for r in effects if r['trial']==str(trial) and r['event']=='published' and r['reference']==str(candidate)];assert len(published)==2 and all(r['cell_owner']==r['cell_target']==r['handle']==new and r['cell_incarnation']==e['published']['token'] and r['ledger_state']=='2' and r['record_state']=='2' for r in published)
  rolled=[r for r in effects if r['trial']==str(trial) and r['event']=='partial_rollback' and r['reference']==str(candidate)];assert [r['record_state'] for r in rolled]==['3','0'] and all(r['cell_owner']==r['cell_target']==old and r['ledger_state']=='3' and r['applied']=='0' and r['reference_state']=='1' for r in rolled)
  if trial%2:
   assert e['reverse_refused']['phase']=='1' and e['reverse_refused']['completed']=='0' and e['reverse_refused']['new_reserved']=='7' and e['reverse_aborted']['phase']=='2'
   assert e['reverse_refused']['old_storage']==e['reverse_aborted']['old_storage'] and e['reverse_refused']['new_storage']==e['reverse_aborted']['new_storage'] and e['reverse_input_restored']['new_reserved']=='0'
 final=owned[-1];assert final['event']=='removed' and final['binding']==final['handle0']==final['handle1']==final['state0']==final['state1']=='0' and final['closed']=='1'
 assert all(r['cell_owner']==r['cell_target']==r['cell_incarnation']=='0' and r['ledger_state']=='4' and r['applied']=='0' for r in effects if r['event']=='removed')
 entries=rows(a.run/'compiled','entries.csv');assert len(entries)==320 and len({r['ticket'] for r in entries if r['event']=='executing'})==160
 assert sum(r['event']=='executing' and r['slot']=='0' for r in entries)==72 and sum(r['event']=='executing' and r['slot']=='1' for r in entries)==88
 for ticket in {r['ticket'] for r in entries}:
  e=[r for r in entries if r['ticket']==ticket];assert [r['event'] for r in e]==['executing','returned'] and e[0]['holders']=='1' and e[1]['holders']==e[1]['code_version']=='0' and e[0]['code_version']==e[0]['binding']
  assert all(r['slot']==e[0]['slot'] and r['binding']==r['cell_owner']==r['cell_target']==e[0]['binding'] and r['cell_incarnation']==e[0]['cell_incarnation'] for r in e)
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');previous=retained_work_members(baseline,objects+('workload',));regression=retained_work_members(a.regression,objects+('workload',));current=retained_work_members(a.run,objects+('workload',))
 for name in objects:
  assert executable(previous[name])==executable(regression[name]);check(a.regression,name,len(executable(regression[name])),'unchanged preceding wheel executable')
 for name in ('v1.o','v2.o'):
  assert executable(current[name])==executable(previous[name]);check(a.run,name,len(executable(current[name])),'unchanged original Linux provider executable')
 if a.first:
  for name in streams+('migrations.csv',):
   assert raw(a.run/'compiled',name)==raw(a.first/'compiled',name)==raw(a.first/'native',name);check(a.run,name,len(rows(a.run/'compiled',name)),'unchanged first complete layout workflow after macro and whitespace cleanup')
  first=retained_work_members(a.first,objects)
  for name in objects:
   assert executable(current[name])==executable(first[name]);check(a.run,name,len(executable(current[name])),'unchanged layout executable after macro and whitespace cleanup')
 if a.first_regression:
  for name in streams:
   assert raw(a.first_regression/'native',name)==raw(a.first_regression/'compiled',name)==raw(baseline/'compiled',name);check(a.first_regression,name,len(rows(a.first_regression/'compiled',name)),'first complete preceding wheel native/eBPF and retained stream')
  first_regression=retained_work_members(a.first_regression,objects)
  for name in objects:
   assert executable(first_regression[name])==executable(previous[name]);check(a.first_regression,name,len(executable(first_regression[name])),'unchanged first preceding wheel executable')
 assert current['workload']==previous['workload']==regression['workload'];check(a.run,'workload',128,'unchanged BusyBox FIFO producer')
 for run in a.attempts:
  assert raw(run,'failure.log') and not (run/'native').exists();attempts.append(dict(run=run.name,scope='host only; no KVM',diagnostic=next(r for r in raw(run,'failure.log').splitlines() if r.startswith(('FileNotFoundError:','RuntimeError:')))))
 output=dict(context=contexts,results=results,differential=checks,programs=programs,verifier=verifier,timings=timings,trace=traces,migration=[migration],attempts=attempts,cases=cases,ownership=owned,effects=effects,entries=entries,migrations=data,held=rows(a.run/'compiled','held.csv'),contracts=contracts)
 for name,data in output.items():write(HERE/('wheel-layout-'+name+'.csv'),data)
 print(json.dumps(dict(comparisons=len(checks),calls_per_layout_guest=160,cancellations=8,partial_rollbacks=8,reverse_refusals=4,medians_us={mode:{**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')},**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'layout-timings.csv'))/1000 for k in ('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns')},'ordinary_call_us':statistics.median(int(r['call_ns']) for r in rows(a.run/mode,'ordinary.csv'))/1000} for mode in ('native','compiled')}),indent=2))
if __name__=='__main__':main()
