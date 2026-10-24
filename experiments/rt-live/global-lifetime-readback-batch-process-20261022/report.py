#!/usr/bin/env python3
"""Check publication, live process versions and matched control-path prices."""
import argparse,csv,gzip,json,random,re,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
from runtime.transactions import check_replies
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-global-lifetime-readback-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');p.add_argument('--runs',default='matched,checked,final');a=p.parse_args();r=a.raw;runs=a.runs.split(',')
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
 raw=r/run;priced=False;blocks,warmup=6,1;versions=2+3*(blocks+warmup);loads=4*versions
 plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==9 and bool(plan['sessions'][0]['environment'])!=priced
 commands=replies(raw/'compiled/session-0/commands.jsonl.gz')
 if run=='final':
  bad=commands[3];assert bad['op']=='unlink'and bad['errno']==-22 and bad['bindings']==commands[2]['bindings']and bad['history_depth']==commands[2]['history_depth']and bad['functions']==[]and not bad['recovery_pending']
  add(kind='diagnostic option refusal',run=run,arm='task',metric='unchanged_members',value=3,detail='invalid lifetime options refuse unlink before selection or history changes; later inherited views remain exactly versions 1/2')
  commands=commands[:3]+commands[4:]
 assert len(commands)==15 and all(v['errno']==0 for v in commands)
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
 all_requests=replies(raw/'compiled/objects/bench-replies.jsonl.gz');checked=check_replies([dict(v['request'],expect_errno=v['expected_errno'])for v in all_requests],[v['reply']for v in all_requests],scope='global',require_bindings=True);assert checked['active']=={};extra_labels={'retire-mixed','retire-cold','retired-select','retire-again','retired-select-reused-fds','retire-lifetime-status'};extras=[v for v in all_requests if v['label']in extra_labels];records=[v for v in all_requests if v['label']not in extra_labels];assert len(records)==4+22*(blocks+warmup)+1+16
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
   extra=[v for v in extras if v['label']!='retired-select-reused-fds'and v['round']==expected_round and v['order']==order]
   if arm=='reuse':assert not extra
   else:
    assert [v['label']for v in extra]==(['retire-mixed','retire-cold']if run=='baseline'else['retire-mixed','retire-cold','retire-lifetime-status','retired-select','retire-again'])
    mixed,retired=extra[:2]
    if run=='baseline':
     assert all(v['reply']['errno']==-95 and v['reply']['reason']=='task_scope_required'for v in extra)
     assert retired['controller_fds']==mixed['controller_fds']==recovered['controller_fds']
     add(kind='observed resource limitation',run=run,version=staged,metric='retirement_errno',value=-95,detail='verified prepared candidates never selected by this fresh recovery; global framework previously rejected retirement; all loader descriptors remain')
    else:
     assert mixed['reply']['errno']==-125 and mixed['reply']['retired']==[]and mixed['reply']['bindings']==recovered['reply']['bindings']
     assert mixed['controller_fds']==recovered['controller_fds']
     outcomes={v['function']:v for v in mixed['reply']['functions']};assert set(outcomes)==callbacks
     for function,v in outcomes.items():
      assert v['errno']==(-16 if function=='generic_read_dir'else-125)and v['reason']==('candidate_in_use'if function=='generic_read_dir'else'component_incomplete')and not v['applied']
     assert retired['reply']['errno']==0 and retired['reply']['bindings']==recovered['reply']['bindings']and retired['reply']['detached_observers']==0
     dropped=retired['reply']['retired'];assert len(dropped)==4 and {v['function']for v in dropped}==callbacks and {v['candidate']for v in dropped}=={staged}and all(v['program_id']>0 for v in dropped)
     assert all(v['applied']and v['reason']=='retired'for v in retired['reply']['functions'])
     snapshot,stale,again=extra[2:];assert snapshot['reply']['lifetime_polls']==1;assert stale['reply']['errno']==-125 and stale['reply']['bindings']==retired['reply']['bindings']and all(v['errno']==-22 and v['reason']=='invalid_resident_candidate'and not v['applied']for v in stale['reply']['functions'])
     assert again['reply']['errno']==0 and again['reply']['retired']==[]and again['controller_fds']==retired['controller_fds']and all(not v['applied']and v['reason']=='already_retired'for v in again['reply']['functions'])
     for v in extra:assert v['target_loads']==recovered['target_loads']and v['manager_loads']==recovered['manager_loads']
     released=mixed['controller_fds']-retired['controller_fds'];assert released>0
     add(kind='retirement resource benefit',run=run,version=staged,metric='loader_descriptors_released',value=released,detail='four unused targets removed after complete preflight; exact old active bindings preserved; no target or manager loads; repeated retirement closes nothing; no ordinary-call inference')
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
 for metric,n in [('target_loads',loads),('verified_manager_loads',len(attempts)),('cold_journals_released',len(discarded)),('after_reply_max_controller_fds',max(v['controller_fds']for v in all_requests)),('soft_fd_limit',1088)]:
  add(kind='control resources',run=run,metric=metric,value=n,detail='unchanged descriptor and verifier limits; sampled descriptor count after complete workflow, not an instantaneous high-water mark')
 assert max(v['controller_fds']for v in all_requests)<1088;target_loads+=loads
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
 if run=='baseline':assert table(raw/'compiled/objects/retire-lifetimes.csv.gz')==[]and not(raw/'compiled/cold/bench-replies.jsonl.gz').exists()
 else:
  late=[v for v in extras if v['label']=='retired-select-reused-fds'];assert len(late)==1 and late[0]['reply']['errno']==-125 and bindings(late[0]['reply']['bindings'],1)
  receipts=table(raw/'compiled/objects/retire-lifetimes.csv.gz');dropped=[row for v in extras if v['label']=='retire-cold'for row in v['reply']['retired']]
  assert len(receipts)==len(dropped)==28 and len({v['program_id']for v in receipts})==28
  assert {(v['function'],v['candidate'],v['program_id'])for v in receipts}=={(v['function'],str(v['candidate']),str(v['program_id']))for v in dropped}
  assert all(v['lookup_errno']=='-2'and int(v['polls'])>0 for v in receipts)
  # Show actual descriptor reuse in the later successful loads. The closed
  # candidate number still refuses selection after these reuse events.
  attempts_fd=[int(table(path)[-1]['program_fd'])for path in sorted((raw/'compiled/objects').glob('candidate*.load-attempts.csv.gz'))]
  assert len(set(attempts_fd))<len(attempts_fd)
  add(kind='stable retired handle',run=run,metric='closed_candidate_refused_after_later_descriptor_reuse',value=4,detail='four oldest retired member handles still return EINVAL/complete ECANCELED after later target loads reused descriptor numbers; rollback bindings and all probes preserved')
  add(kind='retirement lifetime',run=run,metric='unused_program_IDs_reclaimed_while_groups_live',value=len(receipts),detail='actual bpf_prog_get_fd_by_id returns ENOENT before workers stop; diagnostic polling only, not forced release or quiescence inference')
  cold_all=replies(raw/'compiled/cold/bench-replies.jsonl.gz');bad=[v for v in cold_all if v['label']=='cold-invalid-unlink-options'];cold=[v for v in cold_all if v['label']!='cold-invalid-unlink-options'];assert len(cold)==21
  if bad or run!='matched':
   assert len(bad)==1 and bad[0]['reply']['errno']==-22 and bindings(bad[0]['reply']['bindings'],2)and bad[0]['reply']['functions']==[]
   add(kind='diagnostic option refusal',run=run,arm='global',metric='unchanged_members',value=4,detail='bad unlink options return EINVAL before code entries or undo history change; subsequent probe, rollback, retirement and default-catalog readmission succeed')
  else:assert not bad
  checked=check_replies([dict(v['request'],expect_errno=v['expected_errno'])for v in cold_all],[v['reply']for v in cold_all],scope='global',require_bindings=True);assert checked['active']=={}
  assert [v['label']for v in cold]==['cold-refused','cold-retire','cold-empty-status','cold-retired-select','cold-retire-again','cold-fresh','cold-before-probe','cold-probe','cold-after-probe','cold-rollback','cold-retire-published','cold-held-status','cold-default-link','cold-before-default-probe','cold-default-probe','cold-after-default-probe','cold-default-rollback','cold-default-retire','cold-final-status','cold-targeted-wait','cold-held-wait']
  for v in cold:assert v['reply']['errno']==v['expected_errno']==(-125 if v['label']in ['cold-refused','cold-retired-select']else 0)
  assert cold[0]['reply']['bindings']==cold[1]['reply']['bindings']==cold[2]['reply']['bindings']==[]and 'counts'not in cold[2]['reply']
  assert cold[4]['reply']['retired']==[]and all(v['reason']=='already_retired'and not v['applied']for v in cold[4]['reply']['functions'])
  for index,version in [(5,2),(12,3)]:assert bindings(cold[index]['reply']['bindings'],version)and all(v['applied']and v['stage']=='current_image_verified'for v in cold[index]['reply']['functions'])
  assert 'catalog'not in cold[12]['request']and 'candidates'not in cold[12]['request']
  for index in [9,16,18]:assert not cold[index]['reply']['bindings']
  cold_ids=table(raw/'compiled/cold/retire-lifetimes.csv.gz');assert len(cold_ids)==12 and len({v['program_id']for v in cold_ids})==12 and all(v['lookup_errno']==('-2'if v['candidate']=='1'else'0')for v in cold_ids)
  dropped=[v for i in [1,10,17]for v in cold[i]['reply']['retired']];assert {(v['function'],v['candidate'],v['program_id'])for v in cold_ids}=={(v['function'],str(v['candidate']),str(v['program_id']))for v in dropped}
  for version,first,probe,after in [(2,6,7,8),(3,13,14,15)]:
   assert table(raw/'compiled/cold'/('probe-v'+str(version)+'.csv.gz'))==native_probe;probe_executions+=1;probe_checks+=int(native_probe[0]['checks'])
   x,y=counter_map(cold[first]['reply']),counter_map(cold[after]['reply']);assert set(x)==set(y)
   for(function,candidate),n in x.items():assert y[function,candidate]-n==({'empty_dir_setattr':1,'empty_dir_listxattr':1,'offset_dir_llseek':4,'generic_read_dir':2}[function]if candidate==version else 0)
  aggregate={};per_pid={}
  for v in table(raw/'compiled/cold/call-counts.csv.gz'):
   key=(v['function'],int(v['version']));aggregate[key]=aggregate.get(key,0)+int(v['calls'])
  for v in table(raw/'compiled/cold/call-counts-pid.csv.gz'):
   key=(v['function'],int(v['version']));per_pid[key]=per_pid.get(key,0)+int(v['calls'])
  assert aggregate==per_pid==counter_map(cold[18]['reply'])and len(aggregate)==8
  assert len(list((raw/'compiled/cold').glob('candidate*.exports.csv.gz')))==12
  for scope in ['candidate','journal']:
   paths=list((raw/'compiled/cold').glob(scope+'*.load-attempts.csv.gz'));assert len(paths)==12 and all(table(path)[-1]['load_rc']=='0'for path in paths)
   for path in paths:assert re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(path.with_name(path.name.replace('.load-attempts.csv.gz','.verifier.gz')).read_bytes()).decode())
  assert cold[-1]['target_loads']==cold[-1]['manager_loads']==12
  cold_journal=table(raw/'compiled/cold/link-journal.csv.gz');released=[v for v in cold_journal if v['step'].startswith('retire-cold-')];assert len(released)==12 and all(v['transport_rc']==v['result']=='0'for v in released)
  add(kind='native journal lifetime',run=run,metric='never_published_target_IDs_reclaimed',value=4,detail='retire never-published current journals, publish/rollback/retire version 2, default-catalog readmission as version 3, probe and rollback/retire again; empty-current status and final cleanup succeed; all 12 compiled-manager releases checked; published versions 2/3 retain all eight target IDs through the existing L1 published-graph lease, with no quiescence or final-code-reclamation claim')
  target_loads+=12
# Every identity row is a real diagnostic lookup, separate from loader ownership.
identity_rows=snapshots=0
for phase in runs:
 for scope in ['objects','cold']:
  records=replies(r/phase/'compiled'/scope/'bench-replies.jsonl.gz');known={};closed=set()
  for item in records:
   reply=item['reply']
   if item['request']['op']=='retire'and not reply['errno']:
    for row in reply['retired']:closed.add((row['function'],row['candidate']))
   if item['request'].get('lifetimes')is not True:continue
   if item['request']['op']!='status':assert reply['errno']==-22;continue
   assert reply['errno']==0 and reply['lifetime_polls']>=1
   values=reply['programs'];assert len(values)==item['target_loads'];seen=set();snapshots+=1
   for row in values:
    key=row['function'],row['candidate'];assert key not in seen;seen.add(key)
    assert row['version']==row['candidate']and row['program_id']>0
    if key in known:assert known[key]==row['program_id']
    else:known[key]=row['program_id']
    assert row['resident']==(key not in closed)
    expected=-2 if key in closed and(scope=='objects'or key[1]==1)else 0
    assert row['lookup_errno']==expected
    identity_rows+=1
   add(kind='framework lifetime snapshot',run=phase,arm=scope,metric='program_identity_rows',value=len(values),detail='label='+item['label']+'; loader residency and bpf_prog_get_fd_by_id result checked independently; per-function handle and ID stable through close; diagnostic only, not an atomic snapshot')
  if scope=='objects':assert len(known)==92 and len(closed)==28
  else:assert len(known)==len(closed)==12
 cold=replies(r/phase/'compiled/cold/bench-replies.jsonl.gz');targeted,whole=cold[-2:]
 assert targeted['label']=='cold-targeted-wait'and targeted['reply']['lifetime_polls']==1
 assert {v['candidate']for v in targeted['request']['lifetime_candidates']}=={1}and len(targeted['request']['lifetime_candidates'])==4
 assert whole['label']=='cold-held-wait'and whole['reply']['lifetime_polls']>=2 and whole['end_ns']-whole['begin_ns']>=20_000_000
 for item in [targeted,whole]:assert len([v for v in item['reply']['programs']if not v['resident']and v['lookup_errno']==0])==8 and not item['reply']['bindings']
 add(kind='targeted diagnostic wait',run=phase,metric='unrelated_held_IDs_skipped',value=8,detail='5-second allowed wait returns in one diagnostic poll for four already absent cold IDs, despite eight unrelated held published IDs; whole-set 20ms wait expires with all eight still held; neither operation releases leases')
 released=sum(int(v['value'])for v in rows if v['kind']=='retirement resource benefit'and v['metric']=='loader_descriptors_released'and v['run']==phase);assert released==91
 add(kind='retirement resource benefit',run=phase,metric='total_loader_descriptors_released',value=released,detail='seven four-member cold retirements still release 13 descriptors each; lifetime readback owns no persistent program handles and changes no call path')
add(kind='lifetime readback summary',metric='snapshots',value=snapshots,detail='framework status fields independently checked against retirement receipts and actual direct lookup receipts; both process groups continue with versions 1/2')
add(kind='lifetime readback summary',metric='identity_rows',value=identity_rows,detail='same function/version ID remains stable after loader close; program ownership is not inferred from zero counters or empty bindings')
failed=value(r/'metadata-counterexample-command.json.gz');assert failed['rc']!=0
counter=replies(r/'metadata-counterexample/compiled/cold/bench-replies.jsonl.gz');assert counter[-2]['label']=='cold-fresh'and bindings(counter[-2]['reply']['bindings'],2)and counter[-1]['label']=='cold-invalid-unlink-options'and counter[-1]['reply']['errno']==-22 and not counter[-1]['reply']['bindings']and all(v['applied']for v in counter[-1]['reply']['functions'])
add(kind='observed mutation counterexample',run='metadata-counterexample',metric='KVM_boots',value=2,detail='invalid lifetime options returned EINVAL after unlinking all four members; complete raw failure retained; validation now precedes mutations in both global and task services; no successful differential credit for this pair')
unit=value(r/'runtime-controls.json.gz');assert unit['rc']==0;tests=re.search(r'Ran (\d+) tests',unit['stderr']);assert tests and tests[1]=='24'
add(kind='host controls',metric='passed_runtime_controls',value=tests[1],detail='retirement, complete selection, resident versions and catalog preparation; real compiled/global/task metadata behavior is checked separately in KVM')
for metric,n in [('KVM_boots',1+2*len(runs)+2),('successful_native_pairs',len(runs)),('native_comparisons',9*len(runs)),('source_admitted_members',2),('source_refused_members',1),('new_export_names',0),('runtime_target_callback_loads',target_loads),('runtime_target_task_loads',6*len(runs)),('tracked_task_IDs_reclaimed',6*len(runs)),('checked_state_both_guests',checks),('checked_queries_during_control_both_guests',idle_total),('native_matching_probe_executions',probe_executions),('native_matching_probe_checks',probe_checks),('online_label_delta_checks',snapshot_rows),('refused_complete_offers',refusals),('resident_recoveries',reused),('fresh_recoveries',reloaded)]:add(kind='summary',metric=metric,value=n,detail='one source guest, one failed metadata pair and selected completed native/compiled pairs; positive load/state counts cover completed pairs; unchanged verifier semantics/budget; two process groups retain distinct versions with checked shared state; checked retirement and resource savings, no timing credit')
with a.out.open('w')as stream:
 writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps([v for v in rows if v['kind']in ['summary','retirement resource benefit','lifetime readback summary','targeted diagnostic wait']]))
