#!/usr/bin/env python3
"""Check accepted global bindings, loader handles and retained process versions."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-accepted-group-identity-process-20261023-01'));p.add_argument('--out',type=Path,default=here/'results.csv');p.add_argument('--runs',default='keep,retire');a=p.parse_args();r=a.raw;runs=a.runs.split(',');assert runs and set(runs)<={'keep','retire'}
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(Path(path).read_bytes()).decode().splitlines()))
def replies(path):return [json.loads(v)for v in gzip.decompress(Path(path).read_bytes()).splitlines()]
base_exports={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'};added={'__x64_sys_getgid','__x64_sys_getegid'};callbacks=base_exports|added;tasks={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
assert value(r/'pipeline/summary.json.gz')==dict(selected=2,compiled=2,admitted=2)
assert len(list((r/'pipeline/verify/kvm').glob('*.serial.gz')))==1
for item in value(r/'pipeline/verified.json.gz'):
 verdict=item['verdict'];assert item['function']in added and item['ready']and item['component_closure']and verdict['rc']==0 and verdict['global_root_verified']and verdict['stock_verifier_attempted']and verdict['own_body_verdict']=='admitted'
 instructions=re.findall(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert instructions
 add(kind='fresh original source',function=item['function'],metric='processed_instructions',value=instructions[-1],detail='unchanged source group-identity queries; independently admitted and then checked again in the actual tracing publication context')
add(kind='compiler identity',metric='version',value=gzip.decompress((r/'compiler-identity.txt.gz').read_bytes()).decode().splitlines()[0])
checks=background=observed_calls=credential_sets=credential_reads=0;remaining={};sampled={}
for run in runs:
 raw=r/run;plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==23 and len(plan['nested_sessions'])==1 and value(raw/'nested-0-transactions.json.gz')['active']=={}
 requests=replies(raw/'nested-0-requests.jsonl.gz');responses=replies(raw/'compiled/object-session.jsonl.gz');assert len(requests)==len(responses)
 cases={q['case']:v for q,v in zip(requests,responses)};assert len(cases)==len(requests)
 def binding(reply):return {v['function']:v['candidate']for v in reply['bindings']}
 def base(version):return {n:version for n in base_exports}
 def full(b,a):return {**base(b),**{n:a for n in added}}
 assert binding(cases['first'])==binding(cases['accepted-base'])==base(1)and cases['accepted-base']['history_depth']==0
 for case,mapping in [('grow-first',full(2,1)),('grow-again',full(3,2))]:
  reply=cases[case];assert binding(reply)==mapping and reply['history_depth']==1 and len(reply['functions'])==4 and all(v['applied']and v['stage']=='current_image_verified'for v in reply['functions'])
 assert cases['undo-protected-base']['errno']==-125 and not cases['undo-protected-base']['retired']and binding(cases['undo-protected-base'])==full(2,1)
 assert all(v['errno']==-16 and not v['applied']for v in cases['undo-protected-base']['functions'])
 assert cases['invalid-accept']['errno']==-22 and cases['invalid-accept']['history_depth']==1 and cases['invalid-accept']['bindings']==cases['before-rollback']['bindings']
 assert cases['rollback-growth']['errno']==0 and cases['rollback-growth']['history_depth']==0 and cases['restored-base']['bindings']==cases['accepted-base']['bindings']
 assert cases['no-older-undo']['errno']==-2 and binding(cases['no-older-undo'])==base(1)
 assert cases['accept-growth']['history_depth']==cases['accepted-growth']['history_depth']==0 and cases['accepted-growth']['bindings']==cases['grow-again']['bindings']
 assert binding(cases['remove-added'])==binding(cases['accept-base-only'])==binding(cases['base-only'])==base(3)and cases['accept-base-only']['history_depth']==0
 assert cases['unlink-base']['bindings']==cases['accept-native']['bindings']==cases['final']['bindings']==[]and cases['accept-native']['history_depth']==0
 snapshots={case:reply['programs']for case,reply in cases.items()if 'programs'in reply};final=snapshots['final'];assert len(final)==10
 identities={(v['function'],v['candidate']):v['program_id']for v in final};assert len(set(identities.values()))==10 and all(v>0 for v in identities.values())
 for case,entries in snapshots.items():
  for v in entries:
   assert identities[v['function'],v['candidate']]==v['program_id']and v['lookup_errno']in [0,-2]
   add(kind='global lifetime readback',run=run,function=v['function'],version=v['candidate'],metric='loader_resident',value=int(v['resident']),detail='case='+case+'; program ID='+str(v['program_id'])+'; lookup errno='+str(v['lookup_errno'])+'; sequential availability readback is not quiescence')
 remaining[run]=sum(v['resident']for v in final);sampled[run]=max(sum(v['resident']for v in entries)for entries in snapshots.values())
 if run=='retire':
  expected={'retire-rolled-back':full(2,1),'retire-old-base':base(1),'retire-added':{n:2 for n in added},'retire-final-base':base(3)}
  for case,targets in expected.items():
   reply=cases[case];assert reply['errno']==0 and {v['function']:v['candidate']for v in reply['retired']}==targets
   assert all(v['program_id']==identities[v['function'],v['candidate']]for v in reply['retired'])
  assert sum(v['resident']for v in snapshots['after-rollback-retirement'])==2 and sum(v['resident']for v in snapshots['base-only'])==2 and remaining[run]==0 and sampled[run]==6
  assert all(v['lookup_errno']==0 for v in final)
  assert cases['stale-added']['errno']==-125 and binding(cases['stale-added'])==base(1)and all(v['errno']==-22 and not v['applied']for v in cases['stale-added']['functions'])
  assert cases['again']['errno']==0 and not cases['again']['retired']and cases['again']['detached_observers']==0
 else:assert run=='keep'and remaining[run]==sampled[run]==10 and sum(v['resident']for v in snapshots['after-rollback-retirement'])==6
 add(kind='accepted namespace growth',run=run,metric='new_exports_per_extension',value=2,detail='four-member complete update changes the two base versions and adds GID/effective-GID exports; rollback removes the additions, a later acceptance keeps them, and partial unlink removes only those exports')
 add(kind='loader resources',run=run,metric='final_program_handles_before_exit',value=remaining[run],detail='explicit retirement versus retention; code leases and program availability are reported independently')
 add(kind='loader resources',run=run,metric='maximum_sampled_resident_program_handles',value=sampled[run],detail='named boundary samples, not total descriptors or instantaneous high-water mark')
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
  assert table(raw/arm/'server.csv.gz')==[dict(groups='2',stages='7',errors='0')]
  pids=None;previous=[0,0];inode=None;last_idle=[0,0]
  for stage,label in enumerate(['base','expanded','base-restored','expanded-again','growth-accepted','added-removed','task-retired'],1):
   sample=table(raw/arm/f'directory-{stage}.csv.gz');assert len(sample)==2;records[arm,stage]=sample
   current=[v['pid']for v in sample]
   if pids is None:pids=current
   assert pids==current and len(set(current))==2
   for g,v in enumerate(sample):
    assert v['pid']==v['pgrp']and v['group']==str(g)and v['version']==str(g+1)and v['errors']=='0'
    assert table(raw/arm/f'fs-{stage}-{g}.csv.gz')==[dict(group=str(g),stage=str(stage),link_reads='192',syncs='96',stats='64',link_checks='4960',errors='0')]
    assert int(v['checks'])==4960+(1954+672 if g==0 else 1922+640)and v['seeks']=='385'and v['reads']=='96'and v['queries']=='64'
    assert int(v['credential_checks'])==(672 if g==0 else 640)and v['credential_sets']=='128'and v['credential_reads']=='384'
    if inode is None:inode=v['inode']
    assert v['inode']==inode and previous[g]<int(v['begin_ns'])<int(v['end_ns']);previous[g]=int(v['end_ns']);checks+=int(v['checks']);credential_sets+=128;credential_reads+=384
    idle=int(v['idle_queries']);assert idle>=last_idle[g]
    if stage==7:assert idle==last_idle[g]
    last_idle[g]=idle
    add(kind='live state',run=run,arm=arm,group=g,version=g+1,metric='stage_assertions',value=v['checks'],detail='stage='+label+'; stable PID/PGRP='+v['pid']+'; shared descriptors, positions, masks and detached symlink/ramfs state; private group list/personality and concurrent effective GIDs4101/4102 and UIDs3101/3102 with real GID0; group payload/guards checked during credential replacement; valid and invalid scheduler policies')
    add(kind='checked background progress',run=run,arm=arm,group=g,version=g+1,metric='cumulative_query_rounds',value=idle,detail='stage='+label+'; getgroups payload and guard words plus private personality checked between control operations; final-stage wait deliberately stops these queries before observer retirement')
   assert max(int(v['begin_ns'])for v in sample)<min(int(v['end_ns'])for v in sample)
  assert all(v>0 for v in last_idle);background+=sum(last_idle)
 counts=table(raw/'compiled/session-0/call-counts-pid.csv.gz');globals=table(raw/'compiled/objects/call-counts-pid.csv.gz')
 for g,v in enumerate(records['compiled',1]):
  pid=v['pid'];version=g+1;idle=int(records['compiled',6][g]['idle_queries'])
  for function,expected in [('__x64_sys_getgroups',385+idle),('__x64_sys_personality',385+idle),('__x64_sys_umask',576 if g==0 else 192)]:
   chosen=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in chosen}=={version}and sum(int(t['calls'])for t in chosen)==expected
   add(kind='observed process version',run=run,group=g,function=function,version=version,metric='calls',value=expected,detail='stage/background counts include group and personality checks while effective UID differs; only this process version executes; final checked stage follows loader/observer retirement')
  for function in callbacks:
   expected_versions=[(1,576),(2,288),(3,864)]if function in base_exports else[(1,96),(2,192)]
   for candidate,expected in expected_versions:
    chosen=[t for t in globals if t['tgid']==pid and t['function']==function and int(t['version'])==candidate];assert sum(int(t['calls'])for t in chosen)==expected;observed_calls+=expected
    add(kind='observed batch export',run=run,group=g,function=function,version=candidate,metric='calls',value=expected,detail='actual caller PID/PGRP='+pid+'; added group-identity exports read real GID0 and distinct concurrent effective GIDs4101/4102 while effective UIDs also differ; base policy exports continue after partial unlink')
 for scope,expected in [('session-0',6),('objects',10)]:
  exports=list((raw/'compiled'/scope).glob('candidate*.exports.csv.gz'));assert len(exports)==expected
  for path in exports:
   log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert processed
   add(kind='actual runtime admission',run=run,arm=scope,metric='processed_instructions',value=processed[-1],detail=str(log))
if set(runs)=={'keep','retire'}:
 assert remaining['keep']-remaining['retire']==10 and sampled['keep']-sampled['retire']==4
 add(kind='measured loader resource benefit',metric='handles_released_before_controller_exit',value=10,detail='same deterministic stage work and export-growth sequence; background work recorded separately; ten resident loader handles in retention control versus zero after retirement; no code-reclamation or timing inference')
prior=Path('experiments/rt-live/group-query-common-compiler-20261022/results.csv')
for v in csv.DictReader(prior.open()):
 if v['arm']=='compiled'and v['metric']=='aggregate_loop_ns_gain_percent'and v['kind']in ['current per-process benefit','earlier choice set comparison']:add(kind='prior timing only',run=v['run'],metric=v['kind'],value=v['value'],low=v['low'],high=v['high'],detail=str(prior)+'; narrower-choice benefit does not beat combined uniform version; no new timing claim')
for metric,n in [('KVM_boots',1+2*len(runs)),('native_comparisons',23*len(runs)),('new_function_names',0),('fresh_group_identity_body_admissions',2),('actual_global_target_loads',10*len(runs)),('actual_task_target_loads',6*len(runs)),('observed_global_calls',observed_calls),('stage_assertions',checks),('checked_background_rounds',background),('credential_transition_syscalls',credential_sets),('credential_query_calls_both_guests',credential_reads),('task_IDs_reclaimed',6*len(runs))]:add(kind='summary',metric=metric,value=n,detail='one scoped source admission guest plus declared separate-native pairs; actual export-set growth, credential replacement and stable process views checked; no general shared-state or quiescence proof')
with a.out.open('w')as f:
 writer=csv.DictWriter(f,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps({v['metric']:v['value']for v in rows if v['kind']=='summary'}))
