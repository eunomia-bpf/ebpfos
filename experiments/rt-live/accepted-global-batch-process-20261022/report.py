#!/usr/bin/env python3
"""Check accepted global bindings, loader handles and retained process versions."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-accepted-global-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');p.add_argument('--runs',default='baseline,checked');a=p.parse_args();r=a.raw;runs=a.runs.split(',');assert runs and set(runs)<={'baseline','checked'}
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(Path(path).read_bytes()).decode().splitlines()))
def replies(path):return [json.loads(v)for v in gzip.decompress(Path(path).read_bytes()).splitlines()]
callbacks={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'};tasks={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
assert value(r/'pipeline/summary.json.gz')==dict(selected=2,compiled=2,admitted=2)
assert len(list((r/'pipeline/verify/kvm').glob('*.serial.gz')))==1
for item in value(r/'pipeline/verified.json.gz'):
 verdict=item['verdict'];assert item['function']in callbacks and item['ready']and item['component_closure']and verdict['rc']==0 and verdict['global_root_verified']and verdict['stock_verifier_attempted']and verdict['own_body_verdict']=='admitted'
 instructions=re.findall(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert instructions
 add(kind='fresh original source',function=item['function'],metric='processed_instructions',value=instructions[-1],detail='unchanged source policy queries; independently admitted and then checked again in the actual tracing publication context')
add(kind='compiler identity',metric='version',value=gzip.decompress((r/'compiler-identity.txt.gz').read_bytes()).decode().splitlines()[0])
checks=0;retained={};observed_calls=0
for run in runs:
 raw=r/run;plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==17 and len(plan['nested_sessions'])==1 and value(raw/'nested-0-transactions.json.gz')['active']=={}
 requests=replies(raw/'nested-0-requests.jsonl.gz');outcomes=replies(raw/'compiled/object-session.jsonl.gz');assert len(requests)==len(outcomes)
 cases={q['case']:v for q,v in zip(requests,outcomes)};assert len(cases)==len(requests)
 def selected(reply,version):return len(reply['bindings'])==2 and {v['function']for v in reply['bindings']}==callbacks and all(v['candidate']==version for v in reply['bindings'])
 for case,version in [('first',1),('second',2)]:
  assert selected(cases[case],version)and all(v['applied']and v['stage']=='current_image_verified'for v in cases[case]['functions'])
 for case in ['before','after-invalid','accepted','old-retired']:assert selected(cases[case],2)
 assert cases['after-invalid']['bindings']==cases['before']['bindings']==cases['accepted']['bindings']==cases['old-retired']['bindings']
 before=cases['before']['programs'];assert len(before)==4 and len({v['program_id']for v in before})==4 and all(v['program_id']>0 and v['resident']and v['lookup_errno']==0 for v in before)
 final=cases['final']['programs'];assert {(v['function'],v['candidate'],v['program_id'])for v in before}=={(v['function'],v['candidate'],v['program_id'])for v in final}
 assert cases['unlink']['bindings']==cases['final']['bindings']==[]and all(v['lookup_errno']==0 for v in final)
 retained[run]=sum(v['resident']for v in final)
 if run=='baseline':
  for case in ['invalid-commit','accept','accept-native']:assert cases[case]['errno']==-95 and cases[case]['reason']=='task_scope_required'
  for case in ['retire-old','retire-current']:assert cases[case]['errno']==-125 and not cases[case]['retired']and all(v['errno']==-16 and not v['applied']for v in cases[case]['functions'])
  assert retained[run]==4 and all(v['resident']for v in cases['old-retired']['programs'])
 else:
  assert cases['invalid-commit']['errno']==-22 and cases['invalid-commit']['history_depth']==cases['before']['history_depth']==cases['after-invalid']['history_depth']==2
  assert cases['accept']['errno']==cases['accept-native']['errno']==0 and cases['accept']['history_depth']==cases['accepted']['history_depth']==cases['accept-native']['history_depth']==0
  assert cases['accept']['bindings']==cases['before']['bindings']and cases['accept-native']['bindings']==[]
  assert cases['no-undo']['errno']==-2 and cases['no-undo']['history_depth']==0 and selected(cases['no-undo'],2)
  for case in ['stale-old','stale-current']:assert cases[case]['errno']==-125 and all(v['errno']==-22 and not v['applied']for v in cases[case]['functions'])
  assert selected(cases['stale-old'],2)and cases['stale-current']['bindings']==[]
  for case,candidate in [('retire-old',1),('retire-current',2)]:
   reply=cases[case];assert reply['errno']==0 and len(reply['retired'])==2 and {v['function']for v in reply['retired']}==callbacks and all(v['candidate']==candidate for v in reply['retired'])
   assert {v['program_id']for v in reply['retired']}=={v['program_id']for v in before if v['candidate']==candidate}
  assert sum(v['resident']for v in cases['old-retired']['programs'])==2 and retained[run]==0
  assert not cases['again']['retired']and cases['again']['detached_observers']==0 and all(v['reason']=='already_retired'and not v['applied']for v in cases['again']['functions'])
 for v in final:add(kind='global program lifetime',run=run,function=v['function'],version=v['candidate'],metric='loader_resident',value=int(v['resident']),detail='program ID='+str(v['program_id'])+'; lookup errno=0; published code remains leased by L1 even after loader handles close; acceptance and timeout are not quiescence')
 add(kind='loader resource measurement',run=run,metric='program_handles_remaining_before_controller_exit',value=retained[run],detail='same two source exports and two compiled versions; native selection after unlink; measured before normal controller shutdown; not total descriptor or code-memory accounting')
 commands=replies(raw/'compiled/session-0/commands.jsonl.gz');assert len(commands)==15 and all(v['errno']==0 for v in commands)
 for i in [1,2]:assert {v['function']for v in commands[i]['bindings']}==tasks and all(v['version']==i for v in commands[i]['bindings'])
 assert commands[3]['ready']and commands[3]['inherited_views']==[dict(history=i,bindings=commands[i]['bindings'])for i in [1,2]]and commands[6]['running']
 for i in [4,5,11,12,13]:assert commands[i]['children_drained']and commands[i]['wait_status']==0
 assert commands[7]['bindings']==commands[8]['bindings']==[]and commands[8]['history_depth']==0
 assert len(commands[9]['retired'])==commands[9]['detached_observers']==6
 assert len(commands[10]['programs'])==6 and all(not v['resident']and v['lookup_errno']==0 for v in commands[10]['programs'])
 assert len(commands[14]['programs'])==6 and all(not v['resident']and v['lookup_errno']==-2 for v in commands[14]['programs'])
 records={}
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',run=run,arm=arm,metric='version',value=identity)
  assert table(raw/arm/'server.csv.gz')==[dict(groups='2',stages='5',errors='0')]
  pids=None;previous=[0,0];inode=None
  for stage,label in enumerate(['published','replaced','accepted','unlinked','task-retired'],1):
   sample=table(raw/arm/f'directory-{stage}.csv.gz');assert len(sample)==2;records[arm,stage]=sample
   current=[v['pid']for v in sample]
   if pids is None:pids=current
   assert pids==current and len(set(current))==2
   for g,v in enumerate(sample):
    assert v['pid']==v['pgrp']and v['group']==str(g)and v['version']==str(g+1)and v['errors']=='0'
    assert table(raw/arm/f'fs-{stage}-{g}.csv.gz')==[dict(group=str(g),stage=str(stage),link_reads='192',syncs='96',stats='64',link_checks='4960',errors='0')]
    assert int(v['checks'])==4960+(1954 if g==0 else 1922)and v['seeks']=='385'and v['reads']=='96'and v['queries']=='32'
    if inode is None:inode=v['inode']
    assert v['inode']==inode and previous[g]<int(v['begin_ns'])<int(v['end_ns']);previous[g]=int(v['end_ns']);checks+=int(v['checks'])
    add(kind='live shared state',run=run,arm=arm,group=g,version=g+1,metric='assertions',value=v['checks'],detail='stage='+label+'; stable PID/PGRP='+v['pid']+'; shared descriptors, positions and fs mask; private group list/personality; detached symlink inode, ramfs data and all seven scheduler policies plus invalid policy inputs')
   assert max(int(v['begin_ns'])for v in sample)<min(int(v['end_ns'])for v in sample)
 counts=table(raw/'compiled/session-0/call-counts-pid.csv.gz');globals=table(raw/'compiled/objects/call-counts-pid.csv.gz')
 for g,v in enumerate(records['compiled',1]):
  pid=v['pid'];version=g+1
  for function,expected in [('__x64_sys_getgroups',129),('__x64_sys_personality',129),('__x64_sys_umask',384 if g==0 else 128)]:
   chosen=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in chosen}=={version}and sum(int(t['calls'])for t in chosen)==expected
   add(kind='observed retained process version',run=run,group=g,function=function,version=version,metric='calls',value=expected,detail='this PID/PGRP executes only its selected version; observer closes before final checked stage')
  for function in callbacks:
   for candidate,expected in [(1,288),(2,576)]:
    chosen=[t for t in globals if t['tgid']==pid and t['function']==function and int(t['version'])==candidate];assert sum(int(t['calls'])for t in chosen)==expected;observed_calls+=expected
    add(kind='observed global export',run=run,group=g,function=function,version=candidate,metric='calls',value=expected,detail='actual syscall callers in both retained process groups; acceptance preserves version2 through stage3; baseline acceptance refuses but leaves the same version active')
 for scope,expected in [('session-0',6),('objects',4)]:
  exports=list((raw/'compiled'/scope).glob('candidate*.exports.csv.gz'));assert len(exports)==expected
  for path in exports:
   log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert processed
   add(kind='actual runtime admission',run=run,arm=scope,metric='processed_instructions',value=processed[-1],detail=str(log))
if 'checked'in retained:
 assert retained['checked']==0
 add(kind='measured loader resource benefit',metric='program_handles_released_before_controller_exit',value=4,detail=('baseline four resident after unlink; 'if 'baseline'in retained else'checked run starts with four resident; ')+'checked zero after explicit acceptance and retirement; four published IDs remain available; no quiescence or ordinary-call speedup inferred')
controls=value(r/'host-controls.json.gz');assert controls['rc']==0 and 'Ran 24 tests'in controls['stderr'];add(kind='host controls',metric='passed',value=24,detail='acceptance, rollback depth, selected-version retention, exact retirement, stale handles, archived refusal and nested result checking')
prior=Path('experiments/rt-live/group-query-common-compiler-20261022/results.csv')
for v in csv.DictReader(prior.open()):
 if v['arm']=='compiled'and v['metric']=='aggregate_loop_ns_gain_percent'and v['kind']in ['current per-process benefit','earlier choice set comparison']:add(kind='prior timing only',run=v['run'],metric=v['kind'],value=v['value'],low=v['low'],high=v['high'],detail=str(prior)+'; earlier narrower-choice benefit does not beat combined uniform version; no new timing claim')
for metric,n in [('KVM_boots',1+2*len(runs)),('native_comparisons',17*len(runs)),('new_function_names',0),('fresh_body_admissions',2),('actual_global_target_loads',4*len(runs)),('actual_task_target_loads',6*len(runs)),('observed_global_calls',observed_calls),('assertions_both_pairs',checks),('task_IDs_reclaimed',6*len(runs))]:add(kind='summary',metric=metric,value=n,detail='one source admission guest and matched baseline/fixed separate-native pairs; loader acceptance drops history, not selected bindings or published-code leases; bounded state checks are not a general compatibility proof')
with a.out.open('w')as f:
 writer=csv.DictWriter(f,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps({v['metric']:v['value']for v in rows if v['kind']=='summary'}))
