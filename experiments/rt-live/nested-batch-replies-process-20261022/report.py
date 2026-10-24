#!/usr/bin/env python3
"""Check inner publication replies before crediting native agreement."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
from runtime.transactions import check_replies
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-nested-batch-replies-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(Path(path).read_bytes()).decode().splitlines()))
def replies(path):return [json.loads(v)for v in gzip.decompress(Path(path).read_bytes()).splitlines()]
callbacks={'noop_fsync','generic_read_dir'};tasks={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
add(kind='executed compiler',metric='version',value=gzip.decompress((r/'compiler-identity.txt.gz').read_bytes()).decode().splitlines()[0],detail='recorded clang-18 command used for source/host preparation; LLVM pass paths remain in the recorded frozen tool directories')
for phase,selected,admitted in [('pipeline',2,2)]:
 summary=value(r/phase/'summary.json.gz');assert summary==dict(selected=selected,compiled=selected,admitted=admitted)
 assert len(list((r/phase/'verify/kvm').glob('*.serial.gz')))==1
 for item in value(r/phase/'verified.json.gz'):
  verdict=item['verdict'];assert item['ready']and item['component_closure']
  if item['function']=='dcache_dir_close':assert verdict['rc']==-2 and not verdict['stock_verifier_attempted']and "BTF for extern 'dput'"in verdict['verifier_message']
  else:
   assert verdict['rc']==0 and verdict['stock_verifier_attempted']and verdict['global_root_verified']and verdict['own_body_verdict']=='admitted'
   processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert processed
   add(kind='original source body',run=phase,function=item['function'],metric='processed_instructions',value=processed[-1],detail='body admission is distinct from native-entry emission and actual publication-context admission; unchanged verifier budget')
prepared={v['function']:v for v in value(r/'functions.json.gz')}
assert set(prepared)==callbacks
prepared.update({v['function']:v for v in value('results/rt-symlink-state-batch-process-20261022-01/functions.json.gz')if v['function']not in callbacks})
assert prepared['simple_get_link']['reason']=='native-entry: replacement_result_not_scalar_or_void'
assert prepared['simple_statfs']['status']=='emitted'and all(prepared[n]['status']=='emitted'for n in callbacks)
for name in ['simple_get_link','dcache_dir_close']:add(kind='prior source publication frontier',function=name,metric='stage',value=prepared[name]['stage'],detail=prepared[name]['reason'])
negative=r/'counterexample';negative_plan=value(negative/'plan.json.gz');assert len(negative_plan['nested_sessions'])==1
for arm in ['native','compiled']:
 assert gzip.decompress((negative/arm/'launch.rc.gz').read_bytes()).strip()==b'0'
 assert '#6 SMP PREEMPT'in gzip.decompress((negative/arm/'version.gz').read_bytes()).decode()
assert gzip.decompress((negative/'compiled/session-0/rc.gz').read_bytes()).strip()==b'0'
assert all(v['errno']==0 for v in replies(negative/'compiled/session-0/commands.jsonl.gz'))
assert all(gzip.decompress((negative/'native'/(v['native']+'.gz')).read_bytes())==gzip.decompress((negative/'compiled'/(v['compiled']+'.gz')).read_bytes())for v in negative_plan['compare'])
try:check_plan(negative_plan,negative)
except RuntimeError as error:assert str(error).startswith('nested session 0: named transition failed')
else:raise AssertionError('common runner accepted failed inner publication')
assert not(negative/'differential.json.gz').exists()and not(negative/'nested-0-transactions.json.gz').exists()
failed=value(r/'counterexample-command.json.gz');assert failed['rc']==1 and 'nested session 0: named transition failed'in failed['stderr']
add(kind='KVM counterexample rejected',run='counterexample',metric='matching_outputs_without_publication_credit',value=17,detail='both guests and outer task controller exit zero; one inner complete publication fails; common check rejects using staged inner requests before recording a successful differential')
initial=value(r/'initial-host-controls.json.gz');assert initial['rc']==1 and 'named recovery incomplete or unexpected'in initial['stderr']
add(kind='retained host fixture correction',metric='initial_rc',value=1,detail='the first small host fixture omitted recovery_errno, so its declared-refusal control correctly failed protocol validation; fixture now carries the actual zero recovery result; no checker condition relaxed')
controls=value(r/'host-controls.json.gz');assert controls['rc']==0 and 'Ran 5 tests'in controls['stderr']
add(kind='host controls',metric='passed',value=5,detail='common runner rejects hidden inner failure, missing/truncated output, and changed/deleted host request files; an explicitly expected refusal remains valid')
raw=r/'checked';plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==17 and len(plan['nested_sessions'])==1
nested=value(raw/'nested-0-transactions.json.gz');assert nested['active']=={}
commands=replies(raw/'compiled/session-0/commands.jsonl.gz');assert len(commands)==15 and all(v['errno']==0 for v in commands)
for i in [1,2]:
 assert {v['function']for v in commands[i]['bindings']}==tasks and all(v['version']==i for v in commands[i]['bindings'])
 assert all(v['applied']and v['stage']=='current_image_verified'for v in commands[i]['functions'])
assert commands[3]['ready']and commands[3]['inherited_views']==[dict(history=i,bindings=commands[i]['bindings'])for i in [1,2]]
assert commands[6]['running']and commands[6]['pid']==commands[3]['pid']
for i in [4,5,11,12,13]:assert commands[i]['children_drained']and commands[i]['wait_status']==0
assert commands[7]['bindings']==commands[8]['bindings']==[]and commands[8]['history_depth']==0
assert len(commands[9]['retired'])==commands[9]['detached_observers']==6
assert len(commands[10]['programs'])==6 and all(not v['resident']and v['lookup_errno']==0 for v in commands[10]['programs'])
assert len(commands[14]['programs'])==6 and all(not v['resident']and v['lookup_errno']==-2 for v in commands[14]['programs'])
obj=replies(raw/'compiled/object-session.jsonl.gz');assert len(obj)==12
requests=replies(raw/'nested-0-requests.jsonl.gz');assert len(requests)==len(obj)
checked=check_replies(requests,obj,scope='global',require_bindings=True);assert checked['active']=={}
assert obj[0]['bindings']==obj[1]['bindings']==obj[2]['bindings']==[]
outcomes={v['function']:v for v in obj[1]['functions']};assert set(outcomes)==callbacks|{'simple_statfs','simple_get_link','dcache_dir_close'}
for name in callbacks:assert outcomes[name]['candidate']==1 and outcomes[name]['errno']==-125 and outcomes[name]['stage']=='current_image_verified'and not outcomes[name]['applied']
assert outcomes['simple_statfs']['errno']==-3 and outcomes['simple_statfs']['stage']=='program_load'
for name in ['simple_get_link','dcache_dir_close']:assert outcomes[name]['errno']==-2 and outcomes[name]['stage']=='catalog'
for i,version,stage in [(3,1,'resident'),(5,2,'current_image_verified')]:
 assert {v['function']for v in obj[i]['bindings']}==callbacks and all(v['candidate']==version for v in obj[i]['bindings'])
 assert all(v['applied']and v['stage']==stage for v in obj[i]['functions'])
 add(kind='published source batch',run='checked',version=version,metric='members',value=2,detail='original C source callbacks; refused mixed offer left both prepared members unpublished; resident recovery loads no additional targets; source/type checks precede direct-call publication')
assert obj[7]['bindings']==obj[3]['bindings']and obj[9]['bindings']==obj[11]['bindings']==[]
for i in [4,6,8,10]:assert obj[i]['children_drained']and obj[i]['wait_status']==0
logs=list((raw/'compiled/objects').glob('candidate*.verifier.gz'));negative=[gzip.decompress(v.read_bytes()).decode()for v in logs if "reference type('STRUCT dentry') is ambiguous"in gzip.decompress(v.read_bytes()).decode()];assert len(negative)==1
add(kind='actual publication refusal',run='checked',function='simple_statfs',metric='errno',value=-3,detail='source body admitted; actual tracing/native-entry load refuses ambiguous dentry; no verifier change, fallback load context or successful publication credit')
records={};checks=link_reads=syncs=stats=0
for arm in ['native','compiled']:
 identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',arm=arm,metric='version',value=identity)
 assert table(raw/arm/'server.csv.gz')==[dict(groups='2',stages='5',errors='0')]
 ids=None;inode=None;previous=[0,0]
 for stage,label in enumerate(['published','replaced','restored','unlinked','task-retired'],1):
  observed=table(raw/arm/f'directory-{stage}.csv.gz');assert len(observed)==2;records[arm,stage]=observed
  current=[v['pid']for v in observed]
  if ids is None:ids=current
  assert current==ids and len(set(ids))==2
  for g,v in enumerate(observed):
   extra=table(raw/arm/f'fs-{stage}-{g}.csv.gz');assert extra==[dict(group=str(g),stage=str(stage),link_reads='192',syncs='96',stats='64',link_checks='4384',errors='0')]
   assert v['pid']==v['pgrp']and v['group']==str(g)and v['version']==str(g+1)and v['errors']=='0'and int(v['checks'])==4384+(1954 if g==0 else 1922)
   assert v['seeks']=='385'and v['reads']=='96'and v['queries']=='32'
   if inode is None:inode=v['inode']
   assert v['inode']==inode and previous[g]<int(v['begin_ns'])<int(v['end_ns']);previous[g]=int(v['end_ns'])
   checks+=int(v['checks']);link_reads+=192;syncs+=96;stats+=64
   add(kind='shared state',arm=arm,group=g,version=g+1,metric='assertions',value=v['checks'],detail='stage='+label+'; PID/PGRP='+v['pid']+'; shared descriptor table, directory position and fs mask; private credentials/personality; short symlink held across rename/unlink in detached tmpfs; peer sees replacement handle; ramfs write/sync/readback; native symlink/statfs paths are not counted as compiled')
  assert max(int(v['begin_ns'])for v in observed)<min(int(v['end_ns'])for v in observed)
counts=table(raw/'compiled/session-0/call-counts-pid.csv.gz');callback_counts=table(raw/'compiled/objects/call-counts-pid.csv.gz')
for g,v in enumerate(records['compiled',1]):
 pid=v['pid'];version=g+1
 for function,expected in [('__x64_sys_getgroups',129),('__x64_sys_personality',129),('__x64_sys_umask',384 if g==0 else 128)]:
  selected=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in selected}=={version}and sum(int(t['calls'])for t in selected)==expected
  add(kind='observed process version',group=g,function=function,version=version,metric='calls',value=expected,detail='exact first-four-stage calls by this PID/PGRP; observer retired before final stage, selected views continue to execute')
 for function in callbacks:
  for candidate,expected in [(1,192),(2,96)]:
   selected=[t for t in callback_counts if t['tgid']==pid and t['function']==function and int(t['version'])==candidate];assert sum(int(t['calls'])for t in selected)==expected
   add(kind='observed actual callback',group=g,function=function,version=candidate,metric='calls',value=expected,detail='operations table invoked by this retained process; original/restored version1, replacement version2; ordinary-call timings not measured')
for scope,expected in [('session-0',6),('objects',4)]:
 exports=list((raw/'compiled'/scope).glob('candidate*.exports.csv.gz'));assert len(exports)==expected
 for path in exports:
  log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert processed
  add(kind='actual runtime admission',arm=scope,metric='processed_instructions',value=processed[-1],detail=str(log))
prior=Path('experiments/rt-live/group-query-common-compiler-20261022/results.csv')
for v in csv.DictReader(prior.open()):
 if v['arm']=='compiled'and v['metric']=='aggregate_loop_ns_gain_percent'and v['kind']in ['current per-process benefit','earlier choice set comparison']:
  add(kind='prior timing only',run=v['run'],metric=v['kind'],value=v['value'],low=v['low'],high=v['high'],detail=str(prior)+'; earlier smaller-choice-set benefit does not beat combined uniform version; no new performance claim')
for metric,n in [('KVM_boots',5),('verified_native_pairs',1),('native_comparisons',17),('new_function_names',0),('fresh_source_roots',2),('fresh_body_admissions',2),('published_callback_members',2),('runtime_callback_loads',4),('runtime_task_loads',6),('task_IDs_reclaimed',6),('assertions_both_guests',checks),('symlink_reads_both_guests',link_reads),('syncs_both_guests',syncs),('statfs_both_guests',stats)]:add(kind='summary',metric=metric,value=n,detail='one source-admission guest; common runner rejects the negative KVM pair; checked separate-native pair; checked shared-state cases do not establish general compatibility or zero overhead')
with a.out.open('w')as f:
 writer=csv.DictWriter(f,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps({v['metric']:v['value']for v in rows if v['kind']=='summary'}))
