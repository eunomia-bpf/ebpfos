#!/usr/bin/env python3
"""Compare retained Linux exec-limit state and replacement histories from KVM."""
import argparse,csv,gzip,io,json,re,statistics,struct,tarfile
from pathlib import Path
from run_minmax import ROOT,HERE,retained_work_members
from extract_registered_input import raw,rows,write
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('run','regression','first','first-regression'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();baseline=ROOT/'results/rt-wheel-prepared-abort-20261013-01'
 checks=[];results=[];programs=[];verifier=[];timings=[];contexts=[];traces=[]
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv','effects.csv','entries.csv')
 prior_streams=streams+('migrations.csv','arrivals.csv','arrival-verdict.csv','load-failures.csv','load-failure-verdict.csv','prepared-aborts.csv','prepared-abort-verdict.csv')
 def check(run,name,count,comparison):checks.append(dict(run=run.name,stream=name,rows=count,comparison=comparison,verdict='pass'))
 for run,expected_streams in ((a.run,streams),(a.first,streams),(a.regression,prior_streams),(a.first_regression,prior_streams)):
  for name in expected_streams:
   assert raw(run/'native',name) and raw(run/'native',name)==raw(run/'compiled',name),(run,name)
   if run in (a.regression,a.first_regression):assert raw(run/'compiled',name)==raw(baseline/'compiled',name),(run,name)
   if run==a.first:assert raw(run/'compiled',name)==raw(a.run/'compiled',name),(run,name)
   check(run,name,len(rows(run/'compiled',name)),'complete native/eBPF stream'+(' and retained wheel history' if run in (a.regression,a.first_regression) else ' and final recipe history' if run==a.first else ''))
  contexts.append(dict(run=run.name,**json.loads(raw(run,'context.json'))))
  for mode in ('native','compiled'):
   guest=run/mode;assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   verdict=rows(guest,'verdict.csv');assert len(verdict)==1 and verdict[0]['failures']=='0';results.append(dict(run=run.name,mode=mode,**verdict[0]))
   primary=run in (a.run,a.first);expected=9 if primary else 17
   data=rows(guest,'programs.csv');assert len(data)==len({r['program_id'] for r in data})==expected and len({r['map_id'] for r in data})==(1 if primary else 2)
   if primary:
    assert {k:int(v) for k,v in verdict[0].items()}==dict(loads=9,closes=9,publications=9,source_calls=144,held_calls=8,refusals=49,rollbacks=8,failures=0)
    assert all(r['slots']=='144' and r['functions']=='4' for r in data)
   programs.extend(dict(run=run.name,mode=mode,**r) for r in data)
   for name in ('timings.csv','ordinary.csv'):timings.extend(dict(run=run.name,mode=mode,stream=name,**r) for r in rows(guest,name))
   for log in sorted(guest.glob('*verifier.log.gz')):
    text=gzip.decompress(log.read_bytes()).decode();count=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert count and count[2]=='1000000'
    verifier.append(dict(run=run.name,mode=mode,program=log.name,processed=count[1],limit=count[2],kernel=raw(guest,'version').strip()))
   target=raw(guest,'trace-target').strip();traces.append(dict(run=run.name,mode=mode,target=target,observed_kernel_calls=sum((' '+target+' <-') in line for line in raw(guest,'workload.trace').splitlines()),scope='native kernel BusyBox activity; component entries remain private'))
 context=json.loads(raw(a.run,'context.json'));assert context['binprm'] and not context['wheel'] and context['effects'] and not context['layout'] and context['source_symbol']=='bprm_stack_limits'
 header=raw(a.run,'binprm_types.h');size=int(re.search(r'SOURCE_SIZE_linux_binprm = (\d+)',header)[1]);assert size==408
 offsets={name:int(value) for name,value in re.findall(r'SOURCE_OFFSET_linux_binprm_(\w+) = (\d+)',header)}
 layout=[dict(type='linux_binprm',size=size,member=name,offset=value) for name,value in offsets.items()]
 def storage(record):
  data=bytes.fromhex(record['owned_storage']);assert len(data)==size
  expected=bytearray(size)
  for name in ('argmin','p','argc','envc','stack_limit'):
   fmt='<i' if name in ('argc','envc') else '<Q';offset=offsets['rlim_stack' if name=='stack_limit' else name]
   struct.pack_into(fmt,expected,offset,int(record[name]))
  # rlim_max is caller initialization, and remains zero before the first call.
  if record.get('event')!='initial':struct.pack_into('<Q',expected,offsets['rlim_stack']+8,(1<<64)-1)
  assert data==expected,record
 cases=rows(a.run/'compiled','cases.csv');assert len(cases)==144 and sorted(int(r['iteration']) for r in cases if 1<=int(r['iteration'])<=128)==list(range(1,129))
 assert len({(r['trial'],r['iteration']) for r in cases})==144
 before=0x12345678;categories={};limits=set();counts=set()
 for r in cases:
  storage(r);assert r['before']==r['after']==r['variant'] and int(r['before_argmin'])==before
  p,limit,argc,envc=[int(r[k]) for k in ('p','stack_limit','argc','envc')];limits.add(limit);counts.add((argc,envc));limit=max(min(6291456,limit//4),131072);ptr_size=(max(argc,1)+envc)*8
  category='negative count' if argc<0 or envc<0 else 'pointer reservation exhausts limit' if limit<=ptr_size else 'stack pointer below allowance' if p<limit-ptr_size else 'success'
  wanted=-7 if category!='success' else 0;argmin=before if wanted else p-limit+ptr_size
  assert int(r['status'])==wanted and int(r['argmin'])==argmin
  before=argmin;categories[category]=categories.get(category,0)+1
 assert len(limits)==8 and len(counts)==12 and len(categories)==4
 ownership=rows(a.run/'compiled','ownership.csv');effects=rows(a.run/'compiled','effects.csv');assert len(ownership)==34 and len(effects)==136
 for r in ownership:storage(r)
 for trial in range(8):
  e={r['event']:r for r in ownership if r['trial']==str(trial)};held=e['held_refuses'];rolled=e['partial_rollback'];published=e['published'];retired=e['retired']
  assert held['closed']==held['holder0']=='1' and held['binding']==str(trial+1)
  assert rolled['binding']==held['binding'] and rolled['closed']=='1' and rolled['holder0']==rolled['holder1']=='0'
  assert published['binding']==str(trial+2) and published['closed']=='0' and held['owned_storage']==rolled['owned_storage']==published['owned_storage']
  assert retired['holder0']==retired['holder1']=='0'
  old_case=next(r for r in cases if r['trial']==str(trial) and r['iteration']=='0');new_case=next(r for r in cases if r['trial']==str(trial) and r['iteration']==str(1000+trial))
  assert old_case['owned_storage']==held['owned_storage'] and new_case['owned_storage']==retired['owned_storage'] and old_case['variant']==str(trial%2+1) and new_case['variant']==str(((trial%2)^1)+1)
  selected=[r for r in effects if r['trial']==str(trial) and r['event']=='published' and r['reference']==str((trial%2)^1)]
  assert len(selected)==2 and all(r['cell_owner']==r['cell_target']==str(trial+2) and r['ledger_state']=='2' and r['applied']=='2' for r in selected)
 assert ownership[-1]['binding']==ownership[-1]['handle0']==ownership[-1]['handle1']=='0'
 assert all(r['cell_owner']==r['cell_target']==r['cell_incarnation']=='0' and r['ledger_state']=='4' and r['applied']=='0' for r in effects if r['event']=='removed')
 entries=rows(a.run/'compiled','entries.csv');assert len(entries)==288 and sum(r['event']=='executing' and r['slot']=='0' for r in entries)==sum(r['event']=='executing' and r['slot']=='1' for r in entries)==72
 for i in range(0,len(entries),2):
  entered,returned=entries[i:i+2];assert entered['event']=='executing' and returned['event']=='returned' and entered['ticket']==returned['ticket'] and entered['holders']=='1' and returned['holders']=='0' and entered['code_version']==entered['binding']==entered['cell_owner']==entered['cell_target'] and returned['code_version']=='0'
 objects=('manager.o','v1.o','v2.o','component1.o','component2.o');first=retained_work_members(a.first,objects+('workload',));final=retained_work_members(a.run,objects+('workload',));previous=retained_work_members(baseline,objects+('workload',))
 for name in objects:
  assert executable(first[name])==executable(final[name]);check(a.first,name,len(executable(final[name])),'unchanged executable after orchestration local-name repair')
 for run in (a.regression,a.first_regression):
  retained=retained_work_members(run,objects+('workload',))
  for name in objects:
   assert executable(retained[name])==executable(previous[name]);check(run,name,len(executable(retained[name])),'unchanged preceding wheel executable')
  assert retained['workload']==previous['workload']==final['workload']==first['workload'];check(run,'workload',128,'unchanged BusyBox producer')
 for name in ('source-input.bc','source.bc','linux-time-native-input.bc','linux-time-native.bc','binprm_types.h','contract1.json','contract2.json'):
  assert gzip.decompress((a.first/(name+'.gz')).read_bytes())==gzip.decompress((a.run/(name+'.gz')).read_bytes());check(a.first,name,1,'exact selected source, native IR, generated layout or BTF contract')
 # Capture the final tested orchestration and component source snapshots.
 for name in ('run_time.py','binprm_component.h','binprm_component.c','binprm_control.cpp'):
  assert gzip.decompress((a.run/(name+'.gz')).read_bytes())==(HERE/name).read_bytes(),name
 with tarfile.open(ROOT/'results/wk-history/wk-20261013T184705Z.tar.gz') as t:
  records=[json.loads(x) for x in gzip.decompress(t.extractfile('per-function.jsonl.gz').read()).decode().splitlines()];selected=next(r for r in records if r['function']=='bprm_stack_limits');assert selected['compiled'] and selected['admitted'] and selected['closure_complete']
  table=list(csv.DictReader(io.StringIO(gzip.decompress(t.extractfile('functions.tsv.gz').read()).decode()),delimiter='\t'));function=next(r for r in table if r['function']=='bprm_stack_limits');assert function['id']=='13026' and function['callees']=='' and function['assembly']=='0' and function['indirect']=='0'
 trace=next(r for r in csv.DictReader(open(ROOT/'experiments/m2-busybox-set/canonical-executed.tsv'),delimiter='\t') if r['function']=='bprm_stack_limits');assert trace['events']=='7'
 contracts=[dict(variant=v,**json.loads(raw(a.run,f'contract{v}.json'))) for v in (1,2)];assert contracts[0]['type_versions']==contracts[1]['type_versions'] and contracts[0]['layouts_hash']==contracts[1]['layouts_hash']
 output=dict(selection=[dict({'run':'wk-20261013T184705Z',**selected,**function,**trace})],context=contexts,results=results,differential=checks,programs=programs,verifier=verifier,timings=timings,trace=traces,cases=cases,ownership=ownership,effects=effects,entries=entries,held=rows(a.run/'compiled','held.csv'),contracts=contracts,layout=layout,coverage=[dict(category=k,calls=v) for k,v in categories.items()])
 for name,data in output.items():write(HERE/('binprm-component-'+name+'.csv'),data)
 medians={mode:{k:statistics.median(int(r[k]) for r in rows(a.run/mode,'timings.csv'))/1000 for k in ('prepare_ns','publish_ns','retire_ns')} for mode in ('native','compiled')}
 ordinary={mode:statistics.median(int(r['call_ns']) for r in rows(a.run/mode,'ordinary.csv'))/1000 for mode in ('native','compiled')}
 print(json.dumps(dict(comparisons=len(checks),calls_per_guest=144,medians_us=medians,ordinary_us=ordinary,categories=categories),indent=2))
if __name__=='__main__':main()
