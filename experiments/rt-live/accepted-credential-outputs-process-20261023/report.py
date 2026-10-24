#!/usr/bin/env python3
"""Check accepted global bindings, loader handles and retained process versions."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-accepted-credential-outputs-process-20261023-01'));p.add_argument('--out',type=Path,default=here/'results.csv');p.add_argument('--runs',default='keep,retire');a=p.parse_args();r=a.raw;runs=a.runs.split(',');assert runs and set(runs)<={'keep','retire'}
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(Path(path).read_bytes()).decode().splitlines()))
def replies(path):return [json.loads(v)for v in gzip.decompress(Path(path).read_bytes()).splitlines()]
added={'__x64_sys_getresuid','__x64_sys_getresgid'};tasks={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
assert value(r/'pipeline/summary.json.gz')==dict(selected=2,compiled=2,admitted=2)
assert len(list((r/'pipeline/verify/kvm').glob('*.serial.gz')))==1
for item in value(r/'pipeline/verified.json.gz'):
 verdict=item['verdict'];assert item['function']in added and item['ready']and item['component_closure']and verdict['rc']==0 and verdict['global_root_verified']and verdict['stock_verifier_attempted']and verdict['own_body_verdict']=='admitted'
 instructions=re.findall(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert instructions
 add(kind='fresh original source',function=item['function'],metric='processed_instructions',value=instructions[-1],detail='unchanged source three-output credential queries; independently admitted and then checked again in the actual sleepable task publication context')
add(kind='compiler identity',metric='version',value=gzip.decompress((r/'compiler-identity.txt.gz').read_bytes()).decode().splitlines()[0])
failed=r/'refused';assert value(r/'refused-command.json.gz')['rc']==1
try:check_plan(value(failed/'plan.json.gz'),failed)
except (AssertionError,ValueError,RuntimeError)as failure:
 assert 'nested' in str(failure),str(failure);negative_error=str(failure)
else:raise AssertionError('non-sleepable publication refusal must not count as execution')
logs=[(f,gzip.decompress(f.read_bytes()).decode())for f in (failed/'compiled/objects').glob('candidate*.verifier.gz')];bad=[(f,t)for f,t in logs if 'sleepable global function' in t and 'called in non-sleepable prog' in t];assert len(bad)==4
for function in added:assert sum(function+'() called in non-sleepable prog' in t for _,t in bad)==2
(r/'refusal-replay.json.gz').write_bytes(gzip.compress(json.dumps(dict(rejected=True,error=negative_error,failed_runtime_loads=4)).encode()))
add(kind='retained failure',run='refused',metric='non_sleepable_runtime_load_refusals',value=4,detail='both source bodies admit for sleepable execution, but two attempts per body correctly refuse in the non-sleepable native-entry loader; common nested checker rejects this pair, so it has no differential or execution credit')
checks=background=credential_sets=credential_reads=output_calls=output_faults=probe_checks=probe_calls=probe_faults=target_calls=0;remaining={};sampled={};labels=['first','replaced','restored','readmitted','accepted','uid-removed','task-retired'];fresh=['__x64_sys_getresuid','__x64_sys_getresgid']
for run in runs:
 raw=r/run;plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==35 and len(plan['nested_sessions'])==1 and plan['nested_sessions'][0]['scope']=='task'and value(raw/'nested-0-transactions.json.gz')['active']=={}
 requests=replies(raw/'nested-0-requests.jsonl.gz');responses=replies(raw/'compiled/object-session.jsonl.gz');assert len(requests)==len(responses);cases={q['case']:v for q,v in zip(requests,responses)};assert len(cases)==len(requests)
 def binding(reply):return {v['function']:v['candidate']for v in reply['bindings']}
 def pair(offset):return {n:offset+i for i,n in enumerate(fresh)}
 assert binding(cases['first'])==binding(cases['accepted-base'])==pair(0)and cases['accepted-base']['history_depth']==0
 for case,offset in [('replace',2),('readmit',4)]:
  reply=cases[case];assert binding(reply)==pair(offset)and reply['history_depth']==1 and len(reply['functions'])==2 and all(v['applied']and v['stage']=='current_image_verified'for v in reply['functions'])
 assert cases['protected']['errno']==-125 and not cases['protected']['retired']and binding(cases['protected'])==pair(2)and all(v['errno']==-16 for v in cases['protected']['functions'])
 assert cases['invalid-accept']['errno']==-22 and cases['invalid-accept']['history_depth']==1 and cases['invalid-accept']['bindings']==cases['before-rollback']['bindings']
 assert cases['rollback']['errno']==0 and cases['rollback']['history_depth']==0 and cases['restored']['bindings']==cases['accepted-base']['bindings']
 assert cases['no-older-undo']['errno']==-2 and binding(cases['no-older-undo'])==pair(0)
 assert cases['accept-new']['history_depth']==cases['accepted-new']['history_depth']==0 and binding(cases['accepted-new'])==pair(4)
 assert binding(cases['remove-uid'])==binding(cases['accept-gid-only'])==binding(cases['gid-only'])=={fresh[1]:5}and cases['accept-gid-only']['history_depth']==0
 assert cases['unlink-gid']['bindings']==cases['accept-native']['bindings']==cases['final']['bindings']==[]and cases['accept-native']['history_depth']==0
 snapshots={case:reply['programs']for case,reply in cases.items()if 'programs'in reply};final=snapshots['final'];assert len(final)==6
 identities={v['candidate']:v['program_id']for v in final};assert set(identities)==set(range(6))and len(set(identities.values()))==6 and all(v>0 for v in identities.values())
 for case,entries in snapshots.items():
  for v in entries:
   assert identities[v['candidate']]==v['program_id']and v['function']==fresh[v['candidate']%2]and v['version']==v['candidate']//2+1 and v['lookup_errno']in [0,-2]
   add(kind='task lifetime readback',run=run,function=v['function'],version=v['version'],metric='loader_resident',value=int(v['resident']),detail='case='+case+'; candidate='+str(v['candidate'])+'; program ID='+str(v['program_id'])+'; lookup errno='+str(v['lookup_errno'])+'; sequential readback, never a suspended-frame detector')
 remaining[run]=sum(v['resident']for v in final);sampled[run]=max(sum(v['resident']for v in entries)for entries in snapshots.values())
 if run=='retire':
  expected={'retire-rolled-back':pair(2),'retire-old-base':pair(0),'retire-uid':{fresh[0]:4},'retire-final':{fresh[1]:5}}
  for case,targets in expected.items():
   reply=cases[case];assert reply['errno']==0 and {v['function']:v['candidate']for v in reply['retired']}==targets and all(v['program_id']==identities[v['candidate']]for v in reply['retired'])
  assert sum(v['resident']for v in snapshots['after-rollback-retirement'])==2 and sum(v['resident']for v in snapshots['gid-only'])==1 and remaining[run]==0 and sampled[run]==4 and all(v['lookup_errno']==-2 for v in final)
  assert cases['stale']['errno']==-125 and binding(cases['stale'])==pair(0)and all(v['errno']==-22 and not v['applied']for v in cases['stale']['functions'])
  assert cases['again']['errno']==0 and not cases['again']['retired']and cases['again']['detached_observers']==0
 else:assert remaining[run]==sampled[run]==6 and all(v['lookup_errno']==0 for v in final)
 add(kind='loader resources',run=run,metric='final_program_handles_before_exit',value=remaining[run],detail='six credential-output candidate programs; explicit retirement versus retention')
 add(kind='loader resources',run=run,metric='maximum_sampled_resident_program_handles',value=sampled[run],detail='named boundary samples, not an instantaneous descriptor high-water mark')
 add(kind='task program availability',run=run,metric='IDs_absent_before_controller_exit',value=sum(v['lookup_errno']==-2 for v in final),detail='all synchronous callers already drained; immutable task graphs keep their owners independently; no global tracing quiescence inference')
 commands=replies(raw/'compiled/session-0/commands.jsonl.gz');assert len(commands)==15 and all(v['errno']==0 for v in commands)
 for i in [1,2]:assert {v['function']for v in commands[i]['bindings']}==tasks and all(v['version']==i for v in commands[i]['bindings'])
 assert commands[3]['ready']and commands[3]['inherited_views']==[dict(history=i,bindings=commands[i]['bindings'])for i in [1,2]]and commands[6]['running']
 for i in [4,5,11,12,13]:assert commands[i]['children_drained']and commands[i]['wait_status']==0
 assert commands[7]['bindings']==commands[8]['bindings']==[]and commands[8]['history_depth']==0
 assert len(commands[9]['retired'])==commands[9]['detached_observers']==6
 assert len(commands[10]['programs'])==6 and all(not v['resident']and v['lookup_errno']==0 for v in commands[10]['programs'])
 assert len(commands[14]['programs'])==6 and all(not v['resident']and v['lookup_errno']==-2 for v in commands[14]['programs'])
 records={};probes={}
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',run=run,arm=arm,metric='version',value=identity)
  assert table(raw/arm/'server.csv.gz')==[dict(groups='2',stages='7',errors='0')]
  pids=None;previous=[0,0];inode=None;last_idle=[0,0]
  for stage,label in enumerate(labels,1):
   sample=table(raw/arm/f'directory-{stage}.csv.gz');assert len(sample)==2;records[arm,stage]=sample
   current=[v['pid']for v in sample]
   if pids is None:pids=current
   assert pids==current and len(set(current))==2
   for g,v in enumerate(sample):
    assert v['pid']==v['pgrp']and v['group']==str(g)and v['version']==str(g+1)and v['errors']=='0'
    assert table(raw/arm/f'fs-{stage}-{g}.csv.gz')==[dict(group=str(g),stage=str(stage),link_reads='192',syncs='96',stats='64',link_checks='4960',errors='0')]
    assert int(v['checks'])==4960+(1954+2080 if g==0 else 1922+2048)and v['seeks']=='385'and v['reads']=='96'and v['queries']=='64'
    assert int(v['credential_checks'])==(2080 if g==0 else 2048)and v['credential_sets']=='128'and v['credential_reads']=='384'
    assert v['credential_outputs']=='320'and v['credential_faults']=='192';output_calls+=320;output_faults+=192
    if inode is None:inode=v['inode']
    assert v['inode']==inode and previous[g]<int(v['begin_ns'])<int(v['end_ns']);previous[g]=int(v['end_ns']);checks+=int(v['checks']);credential_sets+=128;credential_reads+=384
    idle=int(v['idle_queries']);assert idle>=last_idle[g]
    if stage==7:assert idle==last_idle[g]
    last_idle[g]=idle
    add(kind='live state',run=run,arm=arm,group=g,version=g+1,metric='stage_assertions',value=v['checks'],detail='stage='+label+'; stable PID/PGRP='+v['pid']+'; shared descriptors, positions, masks and detached symlink/ramfs state; private group list/personality and concurrent effective GIDs4101/4102 and UIDs3101/3102 with real GID0; group payload/guards and ordered credential output stores checked during credential replacement; valid and invalid scheduler policies')
    add(kind='checked background progress',run=run,arm=arm,group=g,version=g+1,metric='cumulative_query_rounds',value=idle,detail='stage='+label+'; getgroups payload and guard words plus private personality checked between control operations; final-stage wait deliberately stops these queries before observer retirement')
   assert max(int(v['begin_ns'])for v in sample)<min(int(v['end_ns'])for v in sample)
  assert all(v>0 for v in last_idle);background+=sum(last_idle)
  for label in labels[:-1]:
   for g in range(2):
    v=table(raw/arm/f'identity-{label}-{g}.csv.gz');assert len(v)==1;v=v[0];probes[arm,label,g]=v
    assert v['group']==str(g)and v['pid']==v['pgrp']and v['pid']not in pids and v['effective_uid']==str(3101+g)and v['effective_gid']==str(4101+g)and v['checks']=='1408'and v['output_calls']=='320'and v['fault_calls']=='192'and v['errors']=='0'
    assert table(raw/arm/f'probe-{label}-{g}.csv.gz')==[dict(group=str(g),rounds='32',checks='1408',output_calls='320',fault_calls='192',errors='0')]
    probe_checks+=1408;probe_calls+=320;probe_faults+=192
    add(kind='new credential-output caller',run=run,arm=arm,group=g,metric='output_checks',value=1408,detail='stage='+label+'; PID/PGRP='+v['pid']+'; distinct effective UID/GID, real/saved IDs0, valid/aliased outputs, three EFAULT positions and untouched guard words; separate callers while original groups remain live')
 counts=table(raw/'compiled/session-0/call-counts-pid.csv.gz');targets=table(raw/'compiled/objects/call-counts-pid.csv.gz')
 for g,v in enumerate(records['compiled',1]):
  pid=v['pid'];version=g+1;idle=int(records['compiled',6][g]['idle_queries'])
  for function,expected in [('__x64_sys_getgroups',385+idle),('__x64_sys_personality',385+idle),('__x64_sys_umask',576 if g==0 else 192)]:
   chosen=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in chosen}=={version}and sum(int(t['calls'])for t in chosen)==expected
   add(kind='observed process version',run=run,group=g,function=function,version=version,metric='calls',value=expected,detail='stage/background counts include group and personality checks while effective UID differs; only this process version executes; final checked stage follows loader/observer retirement')
  assert not any(v['tgid']==pid for v in targets), 'sleepable additions must not silently replace the original workers immutable views'
 for label,version in [('first',1),('replaced',2),('restored',1),('readmitted',3),('accepted',3),('uid-removed',3)]:
  for g in range(2):
   pid=probes['compiled',label,g]['pid']
   for function in fresh:
    wanted=0 if label=='uid-removed'and function==fresh[0]else 160;chosen=[v for v in targets if v['tgid']==pid and v['function']==function]
    assert sum(int(v['calls'])for v in chosen)==wanted and {int(v['version'])for v in chosen}==({version}if wanted else set());target_calls+=wanted
    add(kind='observed added export',run=run,group=g,function=function,version=version if wanted else 0,metric='calls',value=wanted,detail='stage='+label+'; caller PID/PGRP='+pid+'; five calls per round, including ordered failures and aliasing; removed UID entry returns to native while GID version3 keeps executing')
 for scope in ['session-0','objects']:
  exports=list((raw/'compiled'/scope).glob('candidate*.exports.csv.gz'));assert len(exports)==6
  for path in exports:
   log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert processed
   add(kind='actual runtime admission',run=run,arm=scope,metric='processed_instructions',value=processed[-1],detail=str(log)+'; task syscall entry context')
if set(runs)=={'keep','retire'}:
 assert remaining['keep']-remaining['retire']==6 and sampled['keep']-sampled['retire']==2
 add(kind='measured loader resource benefit',metric='handles_released_before_controller_exit',value=6,detail='same deterministic stages and new-caller probes; six retained handles versus zero, all six retired task IDs absent before controller exit; background progress recorded separately; no timing or global tracing reclamation claim')
prior=Path('experiments/rt-live/group-query-common-compiler-20261022/results.csv')
for v in csv.DictReader(prior.open()):
 if v['arm']=='compiled'and v['metric']=='aggregate_loop_ns_gain_percent'and v['kind']in ['current per-process benefit','earlier choice set comparison']:add(kind='prior timing only',run=v['run'],metric=v['kind'],value=v['value'],low=v['low'],high=v['high'],detail=str(prior)+'; narrower-choice benefit does not beat combined uniform version; no new timing claim')
for metric,n in [('KVM_boots',3+2*len(runs)),('native_comparisons',35*len(runs)),('retained_failed_pairs',1),('new_function_names',0),('fresh_credential_output_body_admissions',2),('actual_added_target_loads',6*len(runs)),('actual_original_target_loads',6*len(runs)),('observed_added_calls',target_calls),('original_stage_assertions',checks),('new_caller_assertions',probe_checks),('total_assertions',checks+probe_checks),('checked_background_rounds',background),('credential_transition_syscalls_in_originals',credential_sets),('original_output_calls_both_guests',output_calls),('original_fault_calls_both_guests',output_faults),('new_caller_output_calls_both_guests',probe_calls),('new_caller_fault_calls_both_guests',probe_faults),('original_task_IDs_reclaimed_after_exit',6*len(runs))]:add(kind='summary',metric=metric,value=n,detail='one source admission guest, one retained refused native-entry pair and the declared successful separate-native task-entry pairs; old groups retain original versions, added exports execute in new callers; no new timing, general shared-state or global quiescence proof')
with a.out.open('w')as f:
 writer=csv.DictWriter(f,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps({v['metric']:v['value']for v in rows if v['kind']=='summary'}))
