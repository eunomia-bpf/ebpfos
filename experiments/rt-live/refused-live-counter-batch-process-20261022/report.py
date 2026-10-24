#!/usr/bin/env python3
"""Check publication, live process versions and matched control-path prices."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-refused-live-counter-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');p.add_argument('--runs',default='matched');a=p.parse_args();r=a.raw;runs=a.runs.split(',')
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
checks=idle_total=target_loads=probe_checks=probe_executions=snapshot_pairs=snapshot_rows=refusals=refusal_label_checks=resident_retries=hot_total=0
for run in runs:
 raw=r/run;priced=False;blocks,warmup=6,1;versions=3+7*(blocks+warmup);loads=4*versions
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
 records=replies(raw/'compiled/objects/bench-replies.jsonl.gz');assert len(records)==3+78*(blocks+warmup)+8+1+16
 current=None;prepared=0;paired={};last_managers=last_targets=0;probe_pids={};hot_versions={1,2};samples=[]
 native_probe=table(raw/'native/probe-native.csv.gz');assert len(native_probe)==1 and native_probe[0]['errors']=='0'
 for index,item in enumerate(records):
  target_delta=item['target_loads']-last_targets;assert target_delta in [0,4];last_targets=item['target_loads']
  delta=item['manager_loads']-last_managers;assert delta in [0,4];last_managers=item['manager_loads']
  request,reply=item['request'],item['reply'];assert reply['errno']==item['expected_errno']==(-125 if item['label']=='refused'else 0)and item['end_ns']>item['begin_ns']and item['cpu']==2
  assert target_delta==(4 if 'catalog'in request else 0)
  if item['label']=='refused':
   refusals+=1;prepared+=1;assert delta==target_delta==4 and bindings(reply['bindings'],current)and not reply['recovery_pending']and reply['recovery_errno']==0
   outcomes={v['function']:v for v in reply['functions']};assert set(outcomes)==callbacks|{'proc_apply_options'}
   for function in callbacks:
    v=outcomes[function];assert v['candidate']==prepared and v['errno']==-125 and v['reason']=='component_incomplete'and v['stage']=='current_image_verified'and not v['applied']
   denied=outcomes['proc_apply_options'];assert denied['errno']==-2 and denied['stage']=='catalog'and denied['preparation_stage']=='admission'and denied['preparation_reason']=='pointer store: stored value is not a BTF pointer'and not denied['applied']
   assert reply['bindings']==records[index-1]['reply']['bindings']
   add(kind='complete batch refusal',run=run,version=prepared,metric='preserved_live_members',value=4,detail='round='+str(item['round'])+'; order='+str(item['order'])+'; ECANCELED -125 after four admitted candidates prepared; procfs member carries fresh verifier refusal; all old bindings remain selected; no pending recovery')
  elif request.get('op')=='link':
   if 'catalog'in request:
    assert delta==4
    prepared+=1;assert bindings(reply['bindings'],prepared)and all(v['applied']and v['stage']=='current_image_verified'for v in reply['functions'])
   else:
    selected=set(request['candidates'].values());assert len(selected)==1;selected=selected.pop();assert bindings(reply['bindings'],selected)and all(v['stage']=='resident'for v in reply['functions'])
   if item['label']in ['fresh','cached','rebuilt']:
    assert current==0 and delta==({'fresh':4,'cached':0,'rebuilt':4}[item['label']])
    trail=records[index-9:index];assert [v['label']for v in trail]==['normalize','reset','erase-slot','prime','reset','native','before-native','native-probe','after-native']
    normalized=trail[0]['reply']['bindings'][0]['candidate'];prime=trail[3]['request']['candidates'];assert set(prime.values())=={2 if item['label']=='cached'else normalized}
    assert all(v['applied']for v in reply['functions'])
    if item['label']=='fresh':hot_versions.add(prepared)
   if item['priced']:
    assert item['label']in ['fresh','cached','rebuilt']and 0<=item['round']<blocks
    elapsed=item['end_ns']-item['begin_ns'];paired.setdefault(item['round'],{})[item['label']]=elapsed;samples.append(item)
    add(kind='control request sample',run=run,metric=item['label']+'_ns',value=elapsed,detail='round='+str(item['round'])+'; order='+str(item['order'])+'; from native; target loads='+str(target_delta)+'; manager loads='+str(delta)+'; four entries; CPU 2; write through complete reply read; IPC/JSON/stock verification/loading/publication included; preparation, probes, scans and reply parsing excluded; observers '+('absent'if priced else'present; diagnostic only'))
   current=reply['bindings'][0]['candidate']
   if item['label']=='resident-retry':
    resident_retries+=1;assert delta==target_delta==0 and current==prepared and all(v['applied']and v['stage']=='resident'for v in reply['functions']);add(kind='resident retry',run=run,version=current,metric='additional_target_loads',value=0,detail='uses the four candidates retained by the immediately preceding refused complete offer; no target or manager load')
  elif request['op']=='unlink':assert not reply['bindings'];current=0
  elif 'bindings'in reply:current=reply['bindings'][0]['candidate']if reply['bindings']else 0
  if item['label']in ['native-probe','published-probe','refused-probe','retried-probe','restored-probe','history-native-probe','history-published-probe']:
   assert reply['children_drained']and reply['wait_status']==0 and str(reply['pid'])not in probe_pids
   assert (current==0)==('native'in item['label']);probe_pids[str(reply['pid'])]=current
   if current:hot_versions.add(current)
   observed=table(raw/'compiled'/(request['stdout'].removeprefix('/output/')+'.gz'));assert observed==native_probe
   probe_checks+=int(observed[0]['checks']);probe_executions+=1
   add(kind='publication probe',run=run,version=current,metric='native_matching_callback_checks',value=observed[0]['checks'],detail='PID='+str(reply['pid'])+'; '+request['stdout']+'; separate ordinary file position; metadata and guarded bytes preserved')
 def counter_map(reply):
  rows=reply['counts'];result={(v['function'],v['version']):v['calls']for v in rows};assert len(result)==len(rows)and all(v>=0 for v in result.values());return result
 online=[];last={}
 paired_labels={'after-native':('before-native','native-probe'),'after-published':('before-published','published-probe'),'after-held':('after-refusal','refused-probe'),'after-retry':('before-retry','retried-probe'),'after-restored':('before-restored','restored-probe'),'history-after-native':('history-before-native','history-native-probe'),'history-after-published':('history-before-published','history-published-probe')}
 for index,item in enumerate(records):
  if item['request'].get('counts')is not True:continue
  values=counter_map(item['reply']);assert set(last)<=set(values)and all(values[k]>=n for k,n in last.items());last=values;online.append(item)
  if item['label']in paired_labels:
   before,probe=records[index-2:index];assert(before['label'],probe['label'])==paired_labels[item['label']]
   first=counter_map(before['reply']);assert set(first)==set(values);version=probe_pids[str(probe['reply']['pid'])]
   for key,n in first.items():
    function,selected=key;expected=({'empty_dir_setattr':1,'empty_dir_listxattr':1,'offset_dir_llseek':4,'generic_read_dir':2}[function]if selected==version else 0);assert values[key]-n==expected
   delta=sum(values[k]-n for k,n in first.items());assert delta==(8 if version else 0);snapshot_pairs+=1;snapshot_rows+=len(values)
   add(kind='online counter differential',run=run,version=version,metric='probe_counter_delta',value=delta,detail='probe PID='+str(probe['reply']['pid'])+'; '+str(len(values))+' unchanged label pairs; all other deltas zero; selected target or retained counters after unlink; task queries continue')
  elif item['label']=='after-refusal':
   before,rejected=records[index-2:index];assert before['label']=='before-refusal'and rejected['label']=='refused'
   assert counter_map(before['reply'])==values and before['reply']['bindings']==rejected['reply']['bindings']==item['reply']['bindings'];refusal_label_checks+=len(values)
   add(kind='refusal counter preservation',run=run,metric='unchanged_labels',value=len(values),detail='no counter label or value changes across complete-offer refusal; four target and manager programs prepared but not published')
  elif item['label']=='before-retry':
   before,retry=records[index-2:index];assert before['label']=='after-held'and retry['label']=='resident-retry';old=counter_map(before['reply']);version=retry['reply']['bindings'][0]['candidate']
   assert set(old)<set(values)and len(values)==len(old)+4 and all(values[k]==n for k,n in old.items())and all(k[1]==version and n==0 for k,n in values.items()if k not in old)
  elif item['label']=='before-restored':
   before,rollback=records[index-2:index];assert before['label']=='after-retry'and rollback['label']=='retry-rollback'and counter_map(before['reply'])==values
 assert len(online)==33*(blocks+warmup)+6 and len(counter_map(obj[0]))==len(counter_map(obj[15]))==loads
 assert counter_map(obj[0])==counter_map(next(v['reply']for v in reversed(records)if v['label']=='history-after-published'))
 history=next(v for v in records if v['label']=='history-unpublish');assert history['reply']['bindings']==[]
 republish=next(v for v in records if v['label']=='history-republish');assert all(v['applied']and v['stage']=='resident'for v in republish['reply']['functions'])
 add(kind='rollback history',run=run,metric='members_returned_to_native_by_final_extra_rollback',value=4,detail='after rolling back the final resident retry, the next rollback reaches the preceding native state; the refused offer did not become the next transaction; subsequent resident republication and probes pass')
 for index,item in enumerate(records):
  if item['label']=='retry-rollback':assert records[index-9]['label']=='before-refusal'and item['reply']['bindings']==records[index-9]['reply']['bindings']
 assert refusals==resident_retries==3*(blocks+warmup)
 assert prepared==versions and last_targets==loads and len(paired)==blocks and all(set(v)=={'fresh','cached','rebuilt'}for v in paired.values())
 for label in ['fresh','cached','rebuilt']:
  assert sorted(v['order']for v in samples if v['label']==label)==[0]*(blocks//3)+[1]*(blocks//3)+[2]*(blocks//3)
  for position in range(3):add(kind='request order',run=run,metric=label+'_position_'+str(position)+'_samples',value=sum(v['order']==position for v in samples if v['label']==label),detail='each of three publication cases appears equally in every position')
 for first,second in [('fresh','cached'),('fresh','rebuilt'),('cached','rebuilt')]:
  order={i:{v['label']:v['order']for v in samples if v['round']==i}for i in range(blocks)}
  before=sum(order[i][first]<order[i][second]for i in range(blocks));assert before==blocks//2
  add(kind='request order',run=run,metric=first+'_before_'+second+'_samples',value=before,detail='opposite order count is equal; pairwise order no longer correlated with manager reuse')
 for label,targets,managers in [('fresh',4,4),('cached',0,0),('rebuilt',0,4)]:add(kind='timed loading work',run=run,metric=label+'_targets_managers',value=str(targets)+'/'+str(managers),detail='every timed request checked against cumulative exported-target and manager-load records; native start')
 for scope,expected in [('session-0',6),('objects',loads)]:
  exports=list((raw/'compiled'/scope).glob('candidate*.exports.csv.gz'));assert len(exports)==expected
  for path in exports:
   log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));numbers=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert numbers
   add(kind='runtime target load',run=run,metric='processed_instructions',value=numbers[-1],detail=scope+'/'+path.name)
  if priced:assert not(raw/'compiled'/scope/'sample-attachments.csv.gz').exists()and not(raw/'compiled'/scope/'call-counts-pid.csv.gz').exists()
 limits=table(raw/'compiled/objects/fd-limits.csv.gz');assert len(limits)==1 and limits[0]['soft_after']=='1088'
 journal=table(raw/'compiled/objects/link-journal.csv.gz');discarded=[v for v in journal if v['step'].startswith('discard-cold-')]
 assert discarded and all(v['transport_rc']==v['result']=='0'for v in discarded)
 closed=[v for v in journal if v['step'].startswith('close-')];assert len(discarded)+len(closed)==last_managers and len(closed)<=8
 add(kind='control resources',run=run,metric='manager_loads',value=last_managers,detail='all manager load-attempt records, including preparation and rebuilding a native-to-resident journal')
 manager_attempts=list((raw/'compiled/objects').glob('journal*.load-attempts.csv.gz'));assert len(manager_attempts)==last_managers
 for path in manager_attempts:
  attempt=table(path);assert attempt and attempt[-1]['load_rc']=='0'
  numbers=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(path.with_name(path.name.replace('.load-attempts.csv.gz','.verifier.gz')).read_bytes()).decode());assert numbers
 add(kind='runtime manager admission',run=run,metric='verified_loads',value=len(manager_attempts),detail='every manager load has a successful stock load and unchanged million-instruction budget')
 add(kind='control resources',run=run,metric='unused_cold_journals_released',value=len(discarded),detail='checked compiled-manager release; version programs remain resident; active/current journal retained')
 add(kind='control resources',run=run,metric='soft_fd_limit',value=limits[0]['soft_after'],detail='same resource limit before and after fix; no verifier or instruction budget change')
 counts_fd=[v['controller_fds']for v in records];assert max(counts_fd)<int(limits[0]['soft_after']);add(kind='control resources',run=run,metric='max_live_controller_fds',value=max(counts_fd),detail='maximum observed after complete replies via child descriptor table; outside timed request interval, not an instantaneous high-water mark')
 target_loads+=loads
 add(kind='loading work',run=run,metric='fresh_target_loads_per_request',value=4,detail='seed, untimed normalization and sampled fresh offers have four admitted target programs each; total target exports='+str(loads))
 add(kind='loading work',run=run,metric='resident_target_loads_per_request',value=0,detail='all four bindings change from native to candidate 2; no new target exports; compiled manager can be rebuilt')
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
  attachments=table(raw/'compiled/objects/sample-attachments.csv.gz');partial=False
  assert {v['rc']for v in attachments}==({'0','-28'}if partial else{'0'})
  attached={(v['function'],int(v['version']))for v in attachments if v['rc']=='0'}
  assert len(attached)==loads and len(attachments)>loads
  maps=table(raw/'compiled/objects/sample-maps.csv.gz');calls_maps=[v for v in maps if v['name']=='calls'];assert {v['max_entries']for v in calls_maps}=={'64'}and len({v['id']for v in calls_maps})==4
  add(kind='counter banks',run=run,metric='unchanged_capacity_counter_banks',value=len({v['id']for v in calls_maps}),detail='actual fixed-size counter map IDs; cumulative labels remain readable after watch detach and reattach')
  counts=table(raw/'compiled/session-0/call-counts-pid.csv.gz');object_counts=table(raw/'compiled/objects/call-counts-pid.csv.gz')
  for g,v in enumerate(all_records['compiled',1]):
   pid=v['pid'];idle=int(v['idle_queries'])
   for function,expected in [('__x64_sys_getgroups',161+idle),('__x64_sys_personality',161+idle),('__x64_sys_umask',480 if g==0 else 160)]:
    selected=[t for t in counts if t['tgid']==pid and t['function']==function];assert {int(t['version'])for t in selected}=={g+1}and sum(int(t['calls'])for t in selected)==expected
    add(kind='observed process version',run=run,group=g,function=function,version=g+1,metric='calls',value=expected,detail='PID/PGRP='+pid+'; includes every recorded idle query plus first five stages; no task reselection on call path')
   for function,first,second in [('empty_dir_setattr',384,448),('empty_dir_listxattr',256,320),('offset_dir_llseek',770,770),('generic_read_dir',576,576)]:
    for version,expected in [(1,first),(2,second)]:
     selected=[t for t in object_counts if t['tgid']==pid and t['function']==function and int(t['version'])==version];assert sum(int(t['calls'])for t in selected)==expected
     add(kind='observed callback',run=run,group=g,function=function,version=version,metric='calls',value=expected,detail='actual shared-table worker; candidate 1 stages 1/3, candidate 2 stages 2/4')
  for pid,version in probe_pids.items():
   for function,expected in [('empty_dir_setattr',1),('empty_dir_listxattr',1),('offset_dir_llseek',4),('generic_read_dir',2)]:
    hits=[v for v in object_counts if v['tgid']==pid and v['function']==function]
    observed=version==0 or (function,version)in attached
    assert sum(int(v['calls'])for v in hits)==(expected if version and observed else 0)
    if hits:assert {int(v['version'])for v in hits}=={version}
    add(kind='observed publication probe'if observed else'unobserved publication probe',run=run,function=function,version=version,metric='recorded_calls',value=(expected if version else 0)if observed else'',detail='probe PID='+pid+('; exact selected compiled version'if observed and version else'; unlinked window: watches detached; counter state only, no absence inference'if observed else'; initial attachment ENOSPC; no execution or absence credit'))
  worker_pids={v['pid']for v in all_records['compiled',1]};assert all(v['tgid']in worker_pids|set(probe_pids)for v in object_counts)
  assert {int(v['version'])for v in object_counts}==hot_versions&{v for _,v in attached}
  hot_total+=len({int(v['version'])for v in object_counts})
  aggregate={};per_pid={}
  for v in table(raw/'compiled/objects/call-counts.csv.gz'):
   key=(v['function'],int(v['version']));aggregate[key]=aggregate.get(key,0)+int(v['calls'])
  for v in object_counts:
   key=(v['function'],int(v['version']));per_pid[key]=per_pid.get(key,0)+int(v['calls'])
  assert set(aggregate)==attached and all(n==per_pid.get(key,0)for key,n in aggregate.items())
  assert aggregate==counter_map(obj[15])
  add(kind='online counter differential',run=run,metric='final_unlinked_labels_reconciled',value=len(aggregate),detail='live status counts after unlink equal final per-CPU and PID exports after releasing observers; counters never reset')
  assert all(v['recursion_misses']=='0'for v in table(raw/'compiled/objects/sample-misses.csv.gz'))
  add(kind='observer readback',run=run,metric='reconciled_counter_labels',value=len(aggregate),detail='per-CPU totals equal all PID counts for every function/version label, including zero labels; no observer recursion misses')
for metric,num in [('KVM_boots',1+2*len(runs)),('successful_native_pairs',len(runs)),('native_comparisons',9*len(runs)),('source_C_admitted_members',2),('source_C_refused_members',1),('new_export_names',0),('runtime_target_callback_loads',target_loads),('runtime_target_task_loads',6*len(runs)),('tracked_task_IDs_reclaimed',6*len(runs)),('counted_state_checks_both_guests',checks),('checked_queries_during_control_both_guests',idle_total),('publication_probe_executions',probe_executions),('publication_probe_checks',probe_checks),('online_probe_snapshot_pairs',snapshot_pairs),('online_label_delta_checks',snapshot_rows),('live_status_snapshots',33*(blocks+warmup)*len(runs)+6*len(runs)),('refused_complete_offers',refusals),('resident_retries_without_target_reload',resident_retries),('refusal_label_preservation_checks',refusal_label_checks),('observed_hot_callback_versions',hot_total)]:add(kind='summary',metric=metric,value=num,detail='one source guest and matched native pair; fresh verifier refusal propagates to complete-offer refusal; prepared candidates reused and rollback skips refused transactions; process versions preserve checked state; timing is diagnostic only')
with a.out.open('w')as stream:
 writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps([v for v in rows if v['kind']in ['summary','control-path benefit']]))
