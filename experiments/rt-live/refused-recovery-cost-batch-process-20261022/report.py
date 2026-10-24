#!/usr/bin/env python3
"""Check publication, live process versions and matched control-path prices."""
import argparse,csv,gzip,json,random,re,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-refused-recovery-cost-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');p.add_argument('--runs',default='counted,priced-a,priced-b');a=p.parse_args();r=a.raw;runs=a.runs.split(',')
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(Path(path).read_bytes()).decode().splitlines()))
def replies(path):return [json.loads(v)for v in gzip.decompress(Path(path).read_bytes()).splitlines()]
callbacks={'empty_dir_setattr','empty_dir_listxattr','offset_dir_llseek','generic_read_dir'};tasks={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
def bindings(items,version):return len(items)==4 and {v['function']for v in items}==callbacks and all(v['candidate']==version and v['physical']in [1,2] for v in items)
summary=value(r/'pipeline/summary.json.gz');assert summary['selected']==summary['compiled']==3 and summary['admitted']==2 and len(list((r/'pipeline/verify/kvm').glob('*.serial.gz')))==1
for item in value(r/'pipeline/verified.json.gz'):
 verdict=item['verdict'];assert item['ready']and item['component_closure']and verdict['stock_verifier_attempted']
 processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert processed
 if item['function']=='proc_apply_options':
  assert verdict['rc']==-13 and verdict['own_body_verdict']=='rejected'and not verdict['global_root_verified']and verdict['verifier_message']=='pointer store: stored value is not a BTF pointer'
  add(kind='fresh verifier refusal',function=item['function'],metric='errno',value=-13,detail=verdict['verifier_message']+'; negative control stays unpublished; original pointer-store checks and budget unchanged')
 else:assert item['function']in callbacks and verdict['rc']==0 and verdict['global_root_verified']and verdict['own_body_verdict']=='admitted'
 add(kind='fresh original C',function=item['function'],metric='verifier_processed_instructions',value=processed[-1],detail='actual current Linux C; two admitted directory exports and one freshly verifier-refused procfs export')
add(kind='executed compiler',metric='version',value=gzip.decompress((r/'compiler-identity.txt.gz').read_bytes()).decode().splitlines()[0],detail='clang used by recorded source and host build commands; LLVM passes and runtime tools remain in the frozen tool directories')
checks=idle_total=target_loads=probe_checks=probe_executions=snapshot_rows=refusals=reused=reloaded=0
for run in runs:
 raw=r/run;priced=run.startswith('priced-');blocks,warmup=(12,1)if priced else(6,1);versions=2+3*(blocks+warmup);loads=4*versions
 plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==9 and bool(plan['sessions'][0]['environment'])!=priced
 commands=replies(raw/'compiled/session-0/commands.jsonl.gz');assert len(commands)==15 and all(v['errno']==0 for v in commands)
 for i in [1,2]:
  assert len(commands[i]['bindings'])==3 and {v['function']for v in commands[i]['bindings']}==tasks and all(v['version']==i for v in commands[i]['bindings'])and all(v['applied']and v['stage']=='current_image_verified'for v in commands[i]['functions'])
 assert commands[3]['ready']and commands[3]['inherited_views']==[dict(history=i,bindings=commands[i]['bindings'])for i in [1,2]]
 assert commands[6]['running']and commands[6]['pid']==commands[3]['pid']
 for i in [4,5,11,12,13]:assert commands[i]['children_drained']and commands[i]['wait_status']==0
 assert commands[7]['bindings']==commands[8]['bindings']==[]and commands[8]['history_depth']==0
 assert len(commands[9]['retired'])==6 and commands[9]['detached_observers']==(0 if priced else 6)
 assert len(commands[10]['programs'])==6 and all(not v['resident']and v['lookup_errno']==0 for v in commands[10]['programs'])
 assert len(commands[14]['programs'])==6 and all(not v['resident']and v['lookup_errno']==-2 for v in commands[14]['programs'])
 add(kind='task lifetime',run=run,metric='tracked_IDs_reclaimed',value=6,detail='target loader handles and observers retired before stage 6; selected views still work; IDs absent after normal exit')
 obj=replies(raw/'compiled/object-session.jsonl.gz');assert len(obj)==16 and all(v['errno']==0 for v in obj)
 assert bindings(obj[0]['bindings'],1)and bindings(obj[1]['bindings'],1)and all(not v['applied']and v['reason']=='already_linked'for v in obj[1]['functions'])
 for i,version in [(5,2),(7,1)]:assert bindings(obj[i]['bindings'],version)and all(v['applied']and v['stage']=='resident'for v in obj[i]['functions'])
 assert obj[11]['bindings']==obj[5]['bindings']and obj[13]['bindings']==obj[15]['bindings']==[]
 for i in [2,3,4,6,8,9,10,12,14]:assert obj[i]['children_drained']and obj[i]['wait_status']==0
 records=replies(raw/'compiled/objects/bench-replies.jsonl.gz');assert len(records)==4+22*(blocks+warmup)+1+16
 native_probe=table(raw/'native/probe-native.csv.gz');assert len(native_probe)==1 and native_probe[0]['errors']=='0'
 assert [v['label']for v in records[:4]]==['seed','seed','native','native-probe']
 assert bindings(records[0]['reply']['bindings'],1)and bindings(records[1]['reply']['bindings'],2)and records[2]['reply']['bindings']==[]
 def counter_map(reply):
  values={(v['function'],v['version']):v['calls']for v in reply['counts']};assert len(values)==len(reply['counts'])and all(n>=0 for n in values.values());return values
 next_version=2;paired={};probe_pids={};hot_versions={1,2};snapshots=0
 for block in range(blocks+warmup):
  expected_round=block-warmup if block>=warmup else-1-block
  for order in range(2):
   index=4+22*block+11*order;trial=records[index:index+11]
   assert [v['label']for v in trial]==['reset','before','refused','recovered','before-published','published-probe','after-published','rollback','before-restored','restored-probe','after-restored']
   reset,before,failed,recovered,first,probe,after,rollback,first_old,probe_old,after_old=trial
   arm='reuse'if(block+(1 if run=='priced-b'else 0)+order)%2==0 else'reload'
   assert all(v['round']==expected_round and v['order']==order and v['cpu']==2 for v in trial)
   assert failed['arm']==recovered['arm']==arm and failed['priced']==recovered['priced']==(block>=warmup)
   assert all(v['end_ns']>v['begin_ns']and v['reply']['errno']==v['expected_errno']==(-125 if v['label']=='refused'else 0)for v in trial)
   assert bindings(before['reply']['bindings'],1)and failed['reply']['bindings']==before['reply']['bindings']and rollback['reply']['bindings']==before['reply']['bindings']
   assert not failed['reply']['recovery_pending']and failed['reply']['recovery_errno']==0
   next_version+=1;staged=next_version;outcomes={v['function']:v for v in failed['reply']['functions']};assert set(outcomes)==callbacks|{'proc_apply_options'}
   for function in callbacks:
    v=outcomes[function];assert v['candidate']==staged and v['errno']==-125 and v['reason']=='component_incomplete'and v['stage']=='current_image_verified'and not v['applied']
   denied=outcomes['proc_apply_options'];assert denied['errno']==-2 and denied['stage']=='catalog'and denied['preparation_stage']=='admission'and denied['preparation_reason']=='pointer store: stored value is not a BTF pointer'and not denied['applied'];refusals+=1
   if arm=='reload':next_version+=1;reloaded+=1
   else:reused+=1
   version=next_version;hot_versions.add(version);assert bindings(recovered['reply']['bindings'],version)
   assert all(v['applied']and v['stage']==('resident'if arm=='reuse'else'current_image_verified')for v in recovered['reply']['functions'])
   if arm=='reuse':assert set(recovered['request']['candidates'].values())=={staged}
   else:assert recovered['request']['catalog']=='/directory-catalog.json'
   expected_work=4 if arm=='reuse'else 8
   assert failed['target_loads']==recovered['target_loads']==before['target_loads']+expected_work
   assert failed['manager_loads']==recovered['manager_loads']==before['manager_loads']+expected_work
   assert failed['workflow_begin_ns']==recovered['workflow_begin_ns']==failed['begin_ns']
   assert failed['workflow_end_ns']==recovered['workflow_end_ns']==recovered['end_ns']
   assert failed['end_ns']<recovered['begin_ns']<recovered['end_ns']
   elapsed=recovered['end_ns']-failed['begin_ns'];prefix=failed['end_ns']-failed['begin_ns'];suffix=recovered['end_ns']-recovered['begin_ns'];decision=recovered['begin_ns']-failed['end_ns']
   assert elapsed==prefix+decision+suffix
   if priced and block>=warmup:paired.setdefault(expected_round,{})[arm]=(elapsed,order)
   for metric,n in [('complete_workflow_ns',elapsed),('refused_request_ns',prefix),('decision_and_encoding_ns',decision),('recovery_request_ns',suffix)]:
    add(kind='workflow sample'if priced and block>=warmup else'workflow diagnostic',run=run,arm=arm,version=version,metric=metric,value=n,detail='round='+str(expected_round)+'; order='+str(order)+'; prepared='+str(staged)+'; target/manager loads='+str(expected_work)+'/'+str(expected_work)+'; same initial version 1; refused offer charged to both paths; first request write through second complete reply read; required first-reply parsing and recovery encoding included; no scans, records, probes or status queries between exchanges; observer '+('absent'if priced else'present: diagnostic only'))
   add(kind='refused complete offer',run=run,arm=arm,version=staged,metric='preserved_live_members',value=4,detail='fresh procfs verifier refusal; ECANCELED; four prepared candidates retained; no failed publication or undo transaction; subsequent successful recovery rollback restores exact old bindings')
   if not priced:
    baseline=counter_map(before['reply']);initial=counter_map(first['reply']);assert set(baseline)<set(initial)and len(initial)==len(baseline)+4
    assert all(initial[k]==n for k,n in baseline.items())and all(k[1]==version and n==0 for k,n in initial.items()if k not in baseline)
    snapshots+=5
    for left,right,selected in [(first,after,version),(first_old,after_old,1)]:
     x,y=counter_map(left['reply']),counter_map(right['reply']);assert set(x)==set(y)
     for(function,candidate),n in x.items():assert y[function,candidate]-n==({'empty_dir_setattr':1,'empty_dir_listxattr':1,'offset_dir_llseek':4,'generic_read_dir':2}[function]if candidate==selected else 0)
     snapshot_rows+=len(x)
    assert counter_map(after['reply'])==counter_map(first_old['reply'])
   for v,selected in [(probe,version),(probe_old,1)]:
    assert v['reply']['children_drained']and v['reply']['wait_status']==0;pid=str(v['reply']['pid']);assert pid not in probe_pids;probe_pids[pid]=selected
    observed=table(raw/'compiled'/(v['request']['stdout'].removeprefix('/output/')+'.gz'));assert observed==native_probe
    probe_executions+=1;probe_checks+=int(observed[0]['checks'])
    add(kind='native matching probe',run=run,version=selected,metric='checked_results',value=observed[0]['checks'],detail='PID='+pid+'; '+v['request']['stdout']+'; publication and rollback preserve metadata, positions, failures and guarded bytes')
 assert next_version==versions and records[-1]['target_loads']==loads
 assert table(raw/'compiled/probe-native.csv.gz')==native_probe;probe_executions+=1;probe_checks+=int(native_probe[0]['checks'])
 assert all(v['reply']['errno']==v['expected_errno']and v['cpu']==2 for v in records)
 for scope,expected in [('session-0',6),('objects',loads)]:
  exports=list((raw/'compiled'/scope).glob('candidate*.exports.csv.gz'));assert len(exports)==expected
  for path in exports:
   log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));numbers=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert numbers
   add(kind='runtime target load',run=run,metric='processed_instructions',value=numbers[-1],detail=scope+'/'+path.name)
  if priced:assert not(raw/'compiled'/scope/'sample-attachments.csv.gz').exists()and not(raw/'compiled'/scope/'call-counts-pid.csv.gz').exists()
 attempts=list((raw/'compiled/objects').glob('journal*.load-attempts.csv.gz'));assert len(attempts)==records[-1]['manager_loads']
 for path in attempts:
  assert table(path)[-1]['load_rc']=='0'
  assert re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(path.with_name(path.name.replace('.load-attempts.csv.gz','.verifier.gz')).read_bytes()).decode())
 limits=table(raw/'compiled/objects/fd-limits.csv.gz');assert len(limits)==1 and limits[0]['soft_after']=='1088'
 journal=table(raw/'compiled/objects/link-journal.csv.gz');discarded=[v for v in journal if v['step'].startswith('discard-cold-')];closed=[v for v in journal if v['step'].startswith('close-')]
 assert discarded and all(v['transport_rc']==v['result']=='0'for v in discarded)and len(discarded)+len(closed)==len(attempts)and len(closed)<=8
 for metric,n in [('target_loads',loads),('verified_manager_loads',len(attempts)),('cold_journals_released',len(discarded)),('after_reply_max_controller_fds',max(v['controller_fds']for v in records)),('soft_fd_limit',1088)]:
  add(kind='control resources',run=run,metric=metric,value=n,detail='unchanged descriptor and verifier limits; sampled descriptor count after complete workflow, not an instantaneous high-water mark')
 assert max(v['controller_fds']for v in records)<1088;target_loads+=loads
 all_records={}
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',run=run,arm=arm,metric='version',value=identity)
  assert table(raw/arm/'server.csv.gz')==[dict(groups='2',stages='6',errors='0')]
  identities=None;previous=[0,0]
  for stage,label in enumerate(['covered','detached','resident-covered','restored-detached','unlinked','task-retired'],1):
   assert table(raw/arm/('stage-'+label+'.csv.gz'))==[dict(stage=label,groups='2',rounds='32',shared_directory='1',shared_fs='1',private_groups='1',shared_empty_inode='1',detached_mount='1',shared_files='1',errors='0')]
   samples=table(raw/arm/('directory-'+str(stage)+'.csv.gz'));assert len(samples)==2;all_records[arm,stage]=samples
   ids=[v['pid']for v in samples]
   if identities is None:identities=ids
   assert len(set(ids))==2 and ids==identities
   for g,v in enumerate(samples):
    assert v['group']==str(g)and v['pid']==v['pgrp']and v['version']==str(g+1)and v['errors']=='0'
    assert int(v['checks'])==int(v['empty_checks'])+int(v['covered_checks'])+int(v['table_checks'])+(1955 if g==0 else 1923)
    assert v['seeks']=='385'and v['reads']=='96'and v['queries']=='32'and v['table_rebinds']=='96'and v['table_reads']=='128'and v['covered_opens']=='32'
    assert int(v['empty_sets'])==int(v['empty_lists'])+64 and int(v['empty_lists'])==(128 if stage in [1,3]else 160)and v['empty_reads']=='64'
    assert previous[g]<int(v['begin_ns'])<int(v['end_ns']);previous[g]=int(v['end_ns']);checks+=int(v['checks'])
    add(kind='shared state',run=run,arm=arm,group=g,version=g+1,metric='counted_checks',value=v['checks'],detail='stage='+label+'; PID/PGRP='+v['pid']+'; shared table close/reuse, masks and positions; private credentials/personality; metadata/xattr refusals; held empty/tmpfs inode across cover/detach/remount; guarded buffers preserved')
   assert max(int(v['begin_ns'])for v in samples)<min(int(v['end_ns'])for v in samples)
  for key in ['inode','empty_inode','covered_inode']:assert len({v[key]for stage in range(1,7)for v in all_records[arm,stage]})==1
  for group in range(2):
   iterations={int(all_records[arm,stage][group]['idle_queries'])for stage in range(1,7)};assert len(iterations)==1;iterations=iterations.pop()
   if arm=='compiled':assert iterations>0
   idle_total+=iterations;add(kind='queries during control work',run=run,arm=arm,group=group,version=group+1,metric='checked_queries',value=iterations,detail='before stage 1 only; full group output/tail guards and personality checked on every iteration; no throughput or ordinary-call-cost claim')
 if not priced:
  attachments=table(raw/'compiled/objects/sample-attachments.csv.gz');assert {v['rc']for v in attachments}=={'0'}
  attached={(v['function'],int(v['version']))for v in attachments};assert attached=={(f,v)for f in callbacks for v in hot_versions}
  # Reload discards its prepared candidates from this publication attempt.
  # They stay resident without observers; no absence claim is made for them.
  assert len(attached)==8+8*(blocks+warmup)and len(attached)<loads
  maps=table(raw/'compiled/objects/sample-maps.csv.gz');calls_maps=[v for v in maps if v['name']=='calls'];assert {v['max_entries']for v in calls_maps}=={'64'}
  counts=table(raw/'compiled/session-0/call-counts-pid.csv.gz');object_counts=table(raw/'compiled/objects/call-counts-pid.csv.gz')
  for g,v in enumerate(all_records['compiled',1]):
   pid=v['pid'];idle=int(v['idle_queries'])
   for function,expected in [('__x64_sys_getgroups',161+idle),('__x64_sys_personality',161+idle),('__x64_sys_umask',480 if g==0 else 160)]:
    selected=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in selected}=={g+1}and sum(int(t['calls'])for t in selected)==expected
    add(kind='observed process version',run=run,group=g,function=function,version=g+1,metric='calls',value=expected,detail='PID/PGRP='+pid+'; versions retained through both control workflows; checked private credentials and shared state')
   for function,one,two in [('empty_dir_setattr',384,448),('empty_dir_listxattr',256,320),('offset_dir_llseek',770,770),('generic_read_dir',576,576)]:
    for version,expected in [(1,one),(2,two)]:assert sum(int(t['calls'])for t in object_counts if t['tgid']==pid and t['function']==function and int(t['version'])==version)==expected
  for pid,version in probe_pids.items():
   for function,expected in [('empty_dir_setattr',1),('empty_dir_listxattr',1),('offset_dir_llseek',4),('generic_read_dir',2)]:
    selected=[v for v in object_counts if v['tgid']==pid and v['function']==function];assert sum(int(v['calls'])for v in selected)==expected and {int(v['version'])for v in selected}=={version}
  aggregate={};per_pid={}
  for v in table(raw/'compiled/objects/call-counts.csv.gz'):
   key=(v['function'],int(v['version']));aggregate[key]=aggregate.get(key,0)+int(v['calls'])
  for v in object_counts:
   key=(v['function'],int(v['version']));per_pid[key]=per_pid.get(key,0)+int(v['calls'])
  assert set(aggregate)==attached and all(n==per_pid.get(key,0)for key,n in aggregate.items())and aggregate==counter_map(obj[15])
  assert all(v['recursion_misses']=='0'for v in table(raw/'compiled/objects/sample-misses.csv.gz'))
  add(kind='online counter differential',run=run,metric='reconciled_published_labels',value=len(aggregate),detail='all per-CPU and PID totals equal final live status; unselected prepared candidates have no watches and receive no absence credit')
  add(kind='online counter differential',run=run,metric='live_status_snapshots',value=snapshots+2,detail='five per trial plus two normal stage status replies; callback counters read at idle boundaries while task queries continue; no atomic snapshot claim')
 if priced:
  assert len(paired)==blocks and all(set(v)=={'reuse','reload'}for v in paired.values())
  for arm in ['reuse','reload']:
   assert sorted(v[arm][1]for v in paired.values())==[0]*6+[1]*6
   for position in range(2):add(kind='balanced request order',run=run,arm=arm,metric='position_'+str(position)+'_samples',value=6,detail='both workflows precede the other six times; first failed offer charged to each')
   add(kind='full workflow price',run=run,arm=arm,metric='median_ns',value=statistics.median(v[arm][0]for v in paired.values()),detail='observer-free; complete refusal plus recovery; IPC, required first reply parse, verification, target and manager loading, publication; scans and probes outside')
  gains=[100*(1-v['reuse'][0]/v['reload'][0])for v in paired.values()];rng=random.Random(20261022);bootstrap=sorted(statistics.median(rng.choices(gains,k=blocks))for _ in range(5000))
  add(kind='full workflow benefit',run=run,metric='reuse_vs_reload_paired_saving_percent',value=statistics.median(gains),low=bootstrap[125],high=bootstrap[4874],detail='12 matched blocks; balanced opposite order; bootstrap over blocks; full refused-offer cost included in both; conditional on this mixed offer and four-function recovery; no ordinary-call or application speed claim')
for metric,n in [('KVM_boots',1+2*len(runs)),('successful_native_pairs',len(runs)),('native_comparisons',9*len(runs)),('source_admitted_members',2),('source_refused_members',1),('new_export_names',0),('runtime_target_callback_loads',target_loads),('runtime_target_task_loads',6*len(runs)),('tracked_task_IDs_reclaimed',6*len(runs)),('checked_state_both_guests',checks),('checked_queries_during_control_both_guests',idle_total),('native_matching_probe_executions',probe_executions),('native_matching_probe_checks',probe_checks),('online_label_delta_checks',snapshot_rows),('refused_complete_offers',refusals),('resident_recoveries',reused),('fresh_recoveries',reloaded)]:add(kind='summary',metric=metric,value=n,detail='one source guest plus selected separate native/compiled pairs; unchanged verifier semantics/budget; two process groups retain distinct versions with checked shared state; recovery price only')
with a.out.open('w')as stream:
 writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps([v for v in rows if v['kind']in ['summary','full workflow price','full workflow benefit']]))
