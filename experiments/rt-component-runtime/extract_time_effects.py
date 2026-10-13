#!/usr/bin/env python3
"""Extract compiled time-entry registrations, rollback and removal in separate KVM guests."""
import argparse,gzip,json,re,statistics
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','first','regression'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--attempts',type=Path,nargs='*',default=[])
 a=p.parse_args();baseline=ROOT/'results/rt-time-component-20261013-04'
 checks=[];results=[];programs=[];verifier=[];contexts=[];timings=[];traces=[]
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv')
 def check(run,stream,count,comparison):checks.append(dict(run=run.name,stream=stream,rows=count,comparison=comparison,verdict='pass'))
 def paired(run,names):
  for name in names:
   assert raw(run/'native',name) and raw(run/'native',name)==raw(run/'compiled',name),str(run/name)
   check(run,name,len(rows(run/'compiled',name)),'complete native/eBPF stream')
 for run in (a.first,a.run):
  paired(run,streams+(('entries.csv',) if run==a.run else ()))
  context=json.loads(raw(run,'context.json'));assert context['effects'];contexts.append(dict(run=run.name,**context))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   result=rows(guest,'verdict.csv')[0];assert {k:int(v) for k,v in result.items()}==dict(loads=9,closes=9,publications=9,source_calls=152,held_calls=8,refusals=74,rollbacks=8,inverse_refusals=9,failures=0);results.append(dict(run=run.name,mode=mode,**result))
   cases=rows(guest,'cases.csv');assert len(cases)==152 and all(r['before']==r['after']==r['variant'] for r in cases)
   assert sum(1<=int(r['iteration'])<=128 for r in cases)==128 and sum(r['iteration']=='0' for r in cases)==8 and sum(1000<=int(r['iteration'])<2000 for r in cases)==8 and sum(int(r['iteration'])>=2000 for r in cases)==8
   assert all(0<=int(r['result_nanoseconds'])<1000000000 and r['result_seconds']==r['owned_seconds'] and r['result_nanoseconds']==r['owned_nanoseconds'] for r in cases)
   data=rows(guest,'programs.csv');assert len(data)==9 and len({r['program_id'] for r in data})==9 and len({r['map_id'] for r in data})==1;programs.extend(dict(run=run.name,mode=mode,**r) for r in data)
   for name in ('timings.csv','ordinary.csv'):timings.extend(dict(run=run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
   for log in sorted(guest.glob('*verifier.log.gz')):
    count=re.search(r'processed (\d+) insns \(limit (\d+)\)',gzip.decompress(log.read_bytes()).decode());assert count and count[2]=='1000000';verifier.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();traces.append(dict(run=run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='native kernel activity under BusyBox, not component routing'))
  ownership=rows(run/'compiled','ownership.csv');effects=rows(run/'compiled','effects.csv');assert len(ownership)==51 and len(effects)==204
  def records(trial,event,reference):return [r for r in effects if r['trial']==str(trial) and r['event']==event and r['reference']==str(reference)]
  for trial in range(8):
   e={r['event']:r for r in ownership if r['trial']==str(trial)};old=str(trial+1);new=str(trial+2);current=trial%2;next=current^1
   assert e['held_refuses']['closed']=='1' and e['held_refuses']['holder0']=='1' and e['held_refuses']['binding']==old
   for event in ('inverse_refused','partial_rollback'):
    assert e[event]['closed']=='1' and e[event]['binding']==old and e[event]['holder0']==e[event]['holder1']=='0'
   assert e['old_reentered']['closed']=='0' and e['old_reentered']['binding']==old
   rollback=records(trial,'partial_rollback',next);assert len(rollback)==2
   assert all(r['ledger_state']=='3' and r['applied']=='0' and r['reference_state']=='1' and r['cell_owner']==r['cell_target']==old for r in rollback)
   assert [r['record_state'] for r in rollback]==['3','0']
   for event in ('published','retired'):
    assert e[event]['binding']==new and e[event]['closed']=='0' and e[event]['holder0']==e[event]['holder1']=='0'
    selected=records(trial,event,next);assert len(selected)==2;assert all(r['handle']==r['ledger_owner']==r['cell_owner']==r['cell_target']==new and r['ledger_state']=='2' and r['reference_state']=='2' and r['applied']==r['recorded']=='2' and r['record_state']=='2' and r['before_owner']==r['before_target']==r['before_incarnation']=='0' and r['after_incarnation']==r['cell_incarnation'] for r in selected)
   old_removed=records(trial,'retired',current);assert len(old_removed)==2;assert all(r['handle']=='0' and r['reference_state']=='0' and r['ledger_state']=='4' and r['applied']=='0' and r['record_state']=='3' and r['cell_owner']==r['cell_target']==new for r in old_removed)
   held=[r for r in cases if r['trial']==str(trial) and r['iteration']=='0'][0]
   retry=[r for r in cases if r['trial']==str(trial) and int(r['iteration'])==2000+trial][0]
   post=[r for r in cases if r['trial']==str(trial) and int(r['iteration'])==1000+trial][0]
   assert retry['variant']==held['variant'] and retry['owned_seconds']==held['owned_seconds'] and retry['owned_nanoseconds']==held['owned_nanoseconds']
   for event in ('inverse_refused','old_reentered','partial_rollback','published'):assert e[event]['seconds']==held['owned_seconds'] and e[event]['nanoseconds']==held['owned_nanoseconds']
   assert e['retired']['seconds']==post['owned_seconds'] and e['retired']['nanoseconds']==post['owned_nanoseconds']
  final=ownership[-1];assert final['event']=='removed' and final['binding']==final['handle0']==final['handle1']==final['state0']==final['state1']=='0' and final['closed']=='1' and final['seconds']=='-4' and final['nanoseconds']=='999999999'
  assert all(r['cell_owner']==r['cell_target']==r['cell_incarnation']=='0' and r['ledger_state']=='4' and r['applied']=='0' and r['record_state']=='3' for r in effects if r['event']=='removed')
 entries=rows(a.run/'compiled','entries.csv');assert len(entries)==304
 for ordinal in range(1,153):
  e=[r for r in entries if r['ordinal']==str(ordinal)];assert [r['event'] for r in e]==['executing','returned'] and e[0]['holders']=='1' and e[1]['holders']==e[1]['code_version']=='0'
  assert all(r['slot']==e[0]['slot'] and r['ticket']==e[0]['ticket'] and r['binding']==r['cell_owner']==r['cell_target']==e[0]['code_version'] and r['cell_incarnation']==e[0]['cell_incarnation'] for r in e) and e[0]['code_version']==e[0]['binding']
 assert sum(r['event']=='executing' and r['slot']=='0' for r in entries)==72 and sum(r['event']=='executing' and r['slot']=='1' for r in entries)==80
 assert len({r['ticket'] for r in entries if r['event']=='executing'})==152
 for name in streams:
  assert raw(a.first/'compiled',name)==raw(a.run/'compiled',name);check(a.run,name,len(rows(a.run/'compiled',name)),'unchanged first/final effect workflow')
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o')
 first=retained_work_members(a.first,objects);final=retained_work_members(a.run,objects);prior=retained_work_members(baseline,objects);regression=retained_work_members(a.regression,objects)
 for name in objects:
  assert executable(first[name])==executable(final[name]);check(a.run,name,len(executable(final[name])),'unchanged executable with entry observations')
 paired(a.regression,streams[:4]);context=json.loads(raw(a.regression,'context.json'));assert not context['effects'];contexts.append(dict(run=a.regression.name,**context))
 for mode in ('native','compiled'):
  guest=a.regression/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0';r=rows(guest,'verdict.csv')[0];assert r['failures']=='0' and r['source_calls']=='144';results.append(dict(run=a.regression.name,mode=mode,**r))
 for name in streams[:4]:
  assert raw(a.regression/'compiled',name)==raw(baseline/'compiled',name);check(a.regression,name,len(rows(a.regression/'compiled',name)),'unchanged complete preceding time workflow')
 for name in objects:
  assert executable(regression[name])==executable(prior[name]);check(a.regression,name,len(executable(regression[name])),'unchanged preceding time executable')
 for name in objects[1:]:
  assert executable(final[name])==executable(prior[name]);check(a.run,name,len(executable(final[name])),'unchanged Linux component executable')
 for v in (1,2):
  name=f'contract{v}.json';assert json.loads(raw(a.run,name))==json.loads(raw(baseline,name));check(a.run,name,1,'unchanged source BTF contract')
 common=[r for r in rows(a.run/'compiled','cases.csv') if int(r['iteration'])<2000];assert common==rows(baseline/'compiled','cases.csv');check(a.run,'cases.csv',len(common),'unchanged complete preceding source cases; eight retry calls additional')
 attempts=[]
 for run in a.attempts:
  guest=run/'native';assert raw(guest,'control.rc').strip()=='12' and not (run/'compiled').exists()
  result=rows(guest,'verdict.csv')[0];assert result['failures']=='152' and result['source_calls']=='152'
  entries_failed=rows(guest,'entries.csv');assert len(entries_failed)==304 and all(r['code_version']==r['holders']=='0' for r in entries_failed if r['event']=='returned')
  for name in ('cases.csv','ownership.csv','held.csv','effects.csv'):
   assert raw(guest,name)==raw(a.first/'native',name);check(run,name,len(rows(guest,name)),'observer-only native failure; complete earlier workflow unchanged')
  passing=rows(a.first/'native','verdict.csv')[0];assert {k:v for k,v in result.items() if k!='failures'}=={k:v for k,v in passing.items() if k!='failures'};check(run,'verdict.csv',1,'unchanged native execution counts; only observer failure count differs')
  failed=retained_work_members(run,objects)
  for name in objects:
   assert executable(failed[name])==executable(final[name]);check(run,name,len(executable(final[name])),'observer correction leaves executable runtime and components unchanged')
  attempts.append(dict(run=run.name,scope='native guest only; compiled guest not launched',source_calls=152,observer_failures=152,reason='Completed slot code_version is cleared by execution_change; corrected observer requires zero after return while registrations remain live.'))
 output=dict(attempts=attempts,context=contexts,results=results,differential=checks,programs=programs,verifier=verifier,timings=timings,trace=traces,cases=rows(a.run/'compiled','cases.csv'),ownership=rows(a.run/'compiled','ownership.csv'),effects=rows(a.run/'compiled','effects.csv'),entries=entries)
 for name,data in output.items():write(HERE/('time-effects-'+name+'.csv'),data)
 print(json.dumps(dict(comparisons=len(checks),calls_per_effect_guest=152,entries_by_slot={0:72,1:80},rollbacks=8,inverse_refusals=9,ordinary_us={mode:statistics.median(int(r['call_ns']) for r in rows(a.run/mode,'ordinary.csv'))/1000 for mode in ('native','compiled')},medians_us={mode:{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')} for mode in ('native','compiled')}),indent=2))
if __name__=='__main__':main()
