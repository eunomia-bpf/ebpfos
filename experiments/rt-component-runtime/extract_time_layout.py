#!/usr/bin/env python3
"""Extract actual generated time-record migration and separate native/eBPF KVM histories."""
import argparse,gzip,json,re,statistics,struct,tarfile
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','first','regression'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--attempts',type=Path,nargs='*',default=[]);p.add_argument('--timed',type=Path);a=p.parse_args()
 baseline=ROOT/'results/rt-time-effects-20261013-03'
 checks=[];results=[];metadata=[];verifier=[];contexts=[];timings=[];traces=[];attempts=[];transforms=[]
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv','entries.csv','migrations.csv')
 def check(run,name,count,comparison):checks.append(dict(run=run.name,stream=name,rows=count,comparison=comparison,verdict='pass'))
 cohorts=[a.first,a.run]+([a.timed] if a.timed else [])
 for run in cohorts:
  context=json.loads(raw(run,'context.json'));assert context['layout'] and context['effects'];contexts.append(dict(run=run.name,publication_timing_scope=('includes a layout timing CSV append' if run==a.timed else 'ends before timing observation; first run has no copy timers'),**context))
  for name in streams:
   assert raw(run/'native',name) and raw(run/'native',name)==raw(run/'compiled',name),str(run/name);check(run,name,len(rows(run/'compiled',name)),'complete native/eBPF stream')
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   result=rows(guest,'verdict.csv')[0];assert {k:int(v) for k,v in result.items()}==dict(loads=9,closes=9,publications=9,source_calls=160,held_calls=8,refusals=126,rollbacks=8,inverse_refusals=9,failures=0);results.append(dict(run=run.name,mode=mode,**result))
   cases=rows(guest,'cases.csv');assert len(cases)==160 and all(r['before']==r['after']==r['variant'] for r in cases)
   for r in cases:
    seconds=int(r['seconds'])+int(r['nanoseconds'])//1000000000;nanoseconds=int(r['nanoseconds'])%1000000000
    assert int(r['result_seconds'])==int(r['owned_seconds'])==seconds and int(r['result_nanoseconds'])==int(r['owned_nanoseconds'])==nanoseconds
   assert sum(1<=int(r['iteration'])<=128 for r in cases)==128 and all(sum(low<=int(r['iteration'])<high for r in cases)==8 for low,high in ((0,1),(1000,2000),(2000,3000),(3000,4000)))
   data=rows(guest,'programs.csv');assert len(data)==9 and len({r['program_id'] for r in data})==9 and len({r['map_id'] for r in data})==2 and all(r['slots']=='141' and r['functions']=='3' for r in data);metadata.extend(dict(run=run.name,mode=mode,**r) for r in data)
   for name in ('timings.csv','ordinary.csv','layout-timings.csv'):timings.extend(dict(run=run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
   for log in sorted(guest.glob('*verifier.log.gz')):
    count=re.search(r'processed (\d+) insns \(limit (\d+)\)',gzip.decompress(log.read_bytes()).decode());assert count and count[2]=='1000000';verifier.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();traces.append(dict(run=run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='native Linux activity under BusyBox; no replaceable route'))
  relayout=json.loads(raw(run,'relayout.json'));migration=json.loads(raw(run,'migration.json'));assert relayout['old_size']==migration['old_size']==16 and relayout['new_size']==migration['new_size']==24 and relayout['source_memory_instructions_changed']==2 and relayout['argument_users']==1 and migration['copied']==2 and migration['default']=='0' and migration['inverse_requires_current_default']
  assert [(r['field'],r['old_offset'],r['new_offset'],r['bytes'],r['operation']) for r in relayout['address_changes']]==[('tv_sec',0,8,8,'store'),('tv_nsec',8,16,8,'store')];assert relayout['from']==migration['from'] and relayout['to']==migration['to'] and migration['from']!=migration['to'];transforms.extend(dict(run=run.name,kind=k,**v) for k,v in (('source',relayout),('migration',migration)))
  owned=rows(run/'compiled','ownership.csv');data=rows(run/'compiled','migrations.csv');effects=rows(run/'compiled','effects.csv');assert len(owned)==len(data)==111 and len(effects)==444
  for r in data:
   assert bytes.fromhex(r['old_storage'])==struct.pack('<qq',int(r['old_seconds']),int(r['old_nanoseconds'])) and bytes.fromhex(r['new_storage'])==struct.pack('<Qqq',int(r['new_reserved']),int(r['new_seconds']),int(r['new_nanoseconds']))
  for trial in range(8):
   e={r['event']:r for r in data if r['trial']==str(trial)};o={r['event']:r for r in owned if r['trial']==str(trial)};old=str(trial+1);new=str(trial+2);candidate=(trial%2)^1
   assert o['held_refuses']['holder0']=='1' and o['held_refuses']['closed']=='1' and o['held_refuses']['binding']==old
   for event in ('cancel_begin','cancel_copied','cancel_aborted','partial_rollback','publication_copied'):
    assert o[event]['binding']==old and o[event]['closed']=='1' and o[event]['holder0']==o[event]['holder1']=='0'
   assert e['cancel_begin']['phase']=='1' and e['cancel_begin']['completed']=='0' and e['cancel_begin']['expected']=='1'
   assert e['cancel_copied']['phase']=='1' and e['cancel_copied']['completed']=='1' and e['cancel_aborted']['phase']=='2' and e['cancel_aborted']['error']=='-125'
   active='new_storage' if trial%2 else 'old_storage';assert e['cancel_begin'][active]==e['cancel_copied'][active]==e['cancel_aborted'][active]
   for event in ('cancel_copied','failed_publication_copied','publication_copied','published'):
    r=e[event];assert r['old_seconds']==r['new_seconds'] and r['old_nanoseconds']==r['new_nanoseconds'] and r['new_reserved']=='0'
   for event in ('cancel_old_updated','partial_rollback','publication_copied','published'):
    assert int(o[event]['seconds'])==int(o['cancel_aborted']['seconds'])+1 and o[event]['nanoseconds']==o['cancel_aborted']['nanoseconds']
   assert e['partial_rollback']['phase']=='2' and e['partial_rollback']['error']=='-116' and e['publication_copied']['phase']=='1' and e['publication_copied']['completed']=='1'
   assert e['published']['phase']=='3' and e['published']['error']=='0' and e['published']['selected']==new and o['published']['binding']==new and o['published']['closed']=='0'
   assert e['published']['token']==e['publication_copied']['token'] and int(e['published']['token'])%2==1
   current=[r for r in effects if r['trial']==str(trial) and r['event']=='published' and r['reference']==str(candidate)];assert len(current)==2 and all(r['cell_owner']==r['cell_target']==r['handle']==new and r['cell_incarnation']==e['published']['token'] and r['ledger_state']=='2' and r['record_state']=='2' for r in current)
   rolled=[r for r in effects if r['trial']==str(trial) and r['event']=='partial_rollback' and r['reference']==str(candidate)];assert len(rolled)==2 and [r['record_state'] for r in rolled]==['3','0'] and all(r['cell_owner']==r['cell_target']==old and r['ledger_state']=='3' and r['applied']=='0' and r['reference_state']=='1' for r in rolled)
   assert o['retired']['binding']==new and o['retired']['closed']=='0' and int(o['retired']['seconds'])==int(o['published']['seconds'])+1
   if trial%2:
    assert e['reverse_refused']['phase']=='1' and e['reverse_refused']['completed']=='0' and e['reverse_refused']['new_reserved']=='7' and e['reverse_aborted']['phase']=='2'
    assert e['reverse_refused']['old_storage']==e['reverse_aborted']['old_storage'] and e['reverse_refused']['new_storage']==e['reverse_aborted']['new_storage'] and e['reverse_input_restored']['new_reserved']=='0'
   if run!=a.first:
    # Actual inactive destination bytes are poisoned before each generated copy.
    target='new_storage' if candidate else 'old_storage';assert e['cancel_begin'][target]==('a5'*24 if candidate else '5a'*16)
  final=owned[-1];assert final['event']=='removed' and final['binding']==final['handle0']==final['handle1']==final['state0']==final['state1']=='0' and final['closed']=='1' and final['seconds']=='-3' and final['nanoseconds']=='999999999'
  assert all(r['cell_owner']==r['cell_target']==r['cell_incarnation']=='0' and r['ledger_state']=='4' and r['applied']=='0' for r in effects if r['event']=='removed')
  entries=rows(run/'compiled','entries.csv');assert len(entries)==320 and sum(r['event']=='executing' and r['slot']=='0' for r in entries)==72 and sum(r['event']=='executing' and r['slot']=='1' for r in entries)==88
  assert len({r['ticket'] for r in entries if r['event']=='executing'})==160
  for ordinal in range(1,161):
   e=[r for r in entries if r['ordinal']==str(ordinal)];assert [r['event'] for r in e]==['executing','returned'] and e[0]['holders']=='1' and e[1]['holders']==e[1]['code_version']=='0' and e[0]['code_version']==e[0]['binding']
   assert all(r['slot']==e[0]['slot'] and r['ticket']==e[0]['ticket'] and r['binding']==r['cell_owner']==r['cell_target']==e[0]['binding'] and r['cell_incarnation']==e[0]['cell_incarnation'] for r in e)
  if run!=a.first:
   for name in streams[:-1]:assert raw(run/'compiled',name)==raw(a.first/'compiled',name);check(run,name,len(rows(run/'compiled',name)),'unchanged complete workflow with poisoned inactive destination')
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');first=retained_work_members(a.first,objects);final=retained_work_members(a.run,objects)
 for run in cohorts[1:]:
  current=retained_work_members(run,objects)
  for name in objects:assert executable(current[name])==executable(first[name]);check(run,name,len(executable(current[name])),'unchanged executable with poisoned inputs and timing')
 for name in streams[:-1]:assert raw(a.regression/'native',name)==raw(a.regression/'compiled',name)==raw(baseline/'compiled',name) and raw(baseline/'compiled',name);check(a.regression,name,len(rows(a.regression/'compiled',name)),'fresh complete preceding effect native/eBPF and retained stream')
 for mode in ('native','compiled'):
  guest=a.regression/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0';r=rows(guest,'verdict.csv')[0];assert r['source_calls']=='152' and r['failures']=='0';results.append(dict(run=a.regression.name,mode=mode,**r))
 previous=retained_work_members(baseline,objects);regression=retained_work_members(a.regression,objects)
 for name in objects:assert executable(previous[name])==executable(regression[name]);check(a.regression,name,len(executable(regression[name])),'unchanged preceding effect executable')
 assert executable(final['v1.o'])==executable(previous['v1.o']);check(a.run,'v1.o',len(executable(final['v1.o'])),'unchanged original Linux provider')
 common=[r for r in rows(a.run/'compiled','cases.csv') if not (1000<=int(r['iteration'])<2000 or int(r['iteration'])>=3000)];prior=[r for r in rows(baseline/'compiled','cases.csv') if not 1000<=int(r['iteration'])<2000];assert common==prior;check(a.run,'cases.csv',len(common),'unchanged ordinary, held and inverse-reentry source cases')
 for run in a.attempts:
  assert raw(run,'failure.log') and not (run/'native').exists();attempts.append(dict(run=run.name,scope='host preparation; no KVM guest',diagnostic=next(r for r in raw(run,'failure.log').splitlines() if r.startswith('RuntimeError:'))))
 output=dict(context=contexts,results=results,differential=checks,programs=metadata,verifier=verifier,timings=timings,trace=traces,transforms=transforms,attempts=attempts,cases=rows(a.run/'compiled','cases.csv'),ownership=rows(a.run/'compiled','ownership.csv'),effects=rows(a.run/'compiled','effects.csv'),entries=rows(a.run/'compiled','entries.csv'),migrations=rows(a.run/'compiled','migrations.csv'),contracts=[dict(variant=v,**json.loads(raw(a.run,f'contract{v}.json'))) for v in (1,2)])
 for name,data in output.items():write(HERE/('time-layout-'+name+'.csv'),data)
 print(json.dumps(dict(comparisons=len(checks),calls_per_layout_guest=160,cancellations=8,partial_rollbacks=8,reverse_refusals=4,medians_us={mode:{**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')},**{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'layout-timings.csv'))/1000 for k in ('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns')}} for mode in ('native','compiled')}),indent=2))
if __name__=='__main__':main()
