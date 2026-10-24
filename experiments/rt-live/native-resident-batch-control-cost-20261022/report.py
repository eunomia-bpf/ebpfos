#!/usr/bin/env python3
"""Check publication, live process versions and matched control-path prices."""
import argparse,csv,gzip,json,random,re,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-native-resident-batch-control-cost-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');p.add_argument('--runs',default='counted,priced-a,priced-b');a=p.parse_args();r=a.raw;runs=a.runs.split(',')
columns=['kind','run','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(Path(path).read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(Path(path).read_bytes()).decode().splitlines()))
def replies(path):return [json.loads(v)for v in gzip.decompress(Path(path).read_bytes()).splitlines()]
callbacks={'empty_dir_setattr','empty_dir_listxattr','offset_dir_llseek','generic_read_dir'};tasks={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
def bindings(items,version):return len(items)==4 and {v['function']for v in items}==callbacks and all(v['candidate']==version and v['physical']in [1,2] for v in items)
summary=value(r/'pipeline/summary.json.gz');assert summary['selected']==summary['compiled']==summary['admitted']==2 and len(list((r/'pipeline/verify/kvm').glob('*.serial.gz')))==1
for item in value(r/'pipeline/verified.json.gz'):
 verdict=item['verdict'];assert item['function']in callbacks and item['ready']and item['component_closure']and verdict['rc']==0 and verdict['stock_verifier_attempted']and verdict['global_root_verified']and verdict['own_body_verdict']=='admitted'
 processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',verdict['verifier_log']);assert processed
 add(kind='fresh original C',function=item['function'],metric='verifier_processed_instructions',value=processed[-1],detail='real current Linux C, original verifier semantics and budget')
checks=idle_total=target_loads=probe_checks=probe_executions=0
for run in runs:
 raw=r/run;priced=run.startswith('priced-');blocks,warmup=(32,2)if priced else(2,1);versions=2+blocks+warmup;loads=4*versions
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
 records=replies(raw/'compiled/objects/bench-replies.jsonl.gz');assert len(records)==2+10*(blocks+warmup)+1+16
 current=None;prepared=0;paired={};last_managers=0;probe_pids={};prices=[];resident_managers={}
 native_probe=table(raw/'native/probe-native.csv.gz');assert len(native_probe)==1 and native_probe[0]['errors']=='0'
 for item in records:
  delta=item['manager_loads']-last_managers;assert delta in [0,4];last_managers=item['manager_loads']
  request,reply=item['request'],item['reply'];assert reply['errno']==0 and item['end_ns']>item['begin_ns']and item['cpu']==2
  if request.get('op')=='link':
   if 'catalog'in request:
    assert delta==4
    prepared+=1;assert bindings(reply['bindings'],prepared)and all(v['applied']and v['stage']=='current_image_verified'for v in reply['functions'])
   else:
    selected=set(request['candidates'].values());assert len(selected)==1;selected=selected.pop();assert bindings(reply['bindings'],selected)and all(v['stage']=='resident'for v in reply['functions'])
   if item['priced']:
    assert current==0 and item['label']in ['fresh','resident']and 0<=item['round']<blocks
    assert all(v['applied']for v in reply['functions']);elapsed=item['end_ns']-item['begin_ns'];paired.setdefault(item['round'],{})[item['label']]=elapsed;prices.append((item['label'],delta,elapsed))
    if item['label']=='resident':resident_managers[item['round']]=delta
    add(kind='control request sample',run=run,metric=item['label']+'_ns',value=elapsed,detail='round='+str(item['round'])+'; order='+str(item['order'])+'; from native; manager loads='+str(delta)+'; four entries; CPU 2; request write through complete reply read; includes framework JSON, verification/loading when fresh and publication; observers '+('absent'if priced else'present; diagnostic only'))
   current=reply['bindings'][0]['candidate']
  elif request['op']=='unlink':assert not reply['bindings'];current=0
  elif 'bindings'in reply and reply['bindings']:current=reply['bindings'][0]['candidate']
  if item['label']in ['native-probe','published-probe']:
   assert reply['children_drained']and reply['wait_status']==0 and str(reply['pid'])not in probe_pids
   assert (current==0)==(item['label']=='native-probe');probe_pids[str(reply['pid'])]=current
   observed=table(raw/'compiled'/(request['stdout'].removeprefix('/output/')+'.gz'));assert observed==native_probe
   probe_checks+=int(observed[0]['checks']);probe_executions+=1
   add(kind='publication probe',run=run,version=current,metric='native_matching_callback_checks',value=observed[0]['checks'],detail='PID='+str(reply['pid'])+'; '+request['stdout']+'; separate ordinary file position; metadata and guarded bytes preserved')
 assert prepared==versions and len(paired)==blocks and all(set(v)=={'fresh','resident'}for v in paired.values())
 for label in ['fresh','resident']:assert sorted(v['order']for v in records if v['priced']and v['label']==label)==[0]*(blocks//2)+[1]*(blocks//2)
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
 if priced:
  counts_fd=[v['controller_fds']for v in records];assert max(counts_fd)<int(limits[0]['soft_after']);add(kind='control resources',run=run,metric='max_live_controller_fds',value=max(counts_fd),detail='measured via child descriptor table after each complete reply, outside timed request interval')
 target_loads+=loads
 add(kind='loading work',run=run,metric='fresh_target_loads_per_request',value=4,detail='seed, warmup and sampled fresh offers have four admitted target programs each; total target exports='+str(loads))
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
    assert sum(int(v['calls'])for v in hits)==(expected if version else 0)
    if hits:assert {int(v['version'])for v in hits}=={version}
    add(kind='observed publication probe',run=run,function=function,version=version,metric='calls',value=expected if version else 0,detail='probe PID='+pid+'; native absence or exact selected compiled version')
  worker_pids={v['pid']for v in all_records['compiled',1]};assert all(v['tgid']in worker_pids|set(probe_pids)for v in object_counts)
  assert {int(v['version'])for v in object_counts}==set(range(1,versions+1))
  attachments=table(raw/'compiled/objects/sample-attachments.csv.gz');assert len(attachments)==loads and all(v['rc']=='0'for v in attachments)
 else:
  gains=[100*(1-paired[i]['resident']/paired[i]['fresh'])for i in range(blocks)];rng=random.Random(20261022);bootstrap=sorted(statistics.median(rng.choices(gains,k=blocks))for _ in range(5000));low,high=bootstrap[125],bootstrap[4874]
  add(kind='control-path benefit',run=run,metric='median_paired_latency_saving_percent',value=statistics.median(gains),low=low,high=high,detail='32 matched blocks; order balanced; same native start; all four bindings change; no observers; bootstrap over blocks; IPC/JSON/verification/load/publication request latency, not ordinary component calls')
  for manager_count in [0,4]:
   selected=[i for i in range(blocks)if resident_managers[i]==manager_count];bucket=[paired[i]['resident']for i in selected];assert len(bucket)==blocks//2
   selected_gains=[100*(1-paired[i]['resident']/paired[i]['fresh'])for i in selected];bootstrap=sorted(statistics.median(rng.choices(selected_gains,k=len(selected_gains)))for _ in range(5000))
   add(kind='control-path benefit',run=run,metric='resident_manager_'+str(manager_count)+'_paired_saving_percent',value=statistics.median(selected_gains),low=bootstrap[125],high=bootstrap[4874],detail='16 matched blocks with this resident manager-load count; paired fresh loads four targets/four managers; cached resident is first in the pair, rebuilt resident second in this sequence; conditional observations, not an isolated cache-effect estimate; bootstrap over blocks')
   add(kind='control-path benefit',run=run,metric='resident_manager_'+str(manager_count)+'_median_ns',value=statistics.median(bucket),detail='samples='+str(len(bucket))+'; target programs reused; manager loads included in the request clock; load counts collected outside it; no observers')
  for label in ['fresh','resident']:add(kind='control-path benefit',run=run,metric=label+'_median_ns',value=statistics.median(v[label]for v in paired.values()),detail='observer-free four-member request round trip on CPU 2')
for metric,num in [('KVM_boots',1+2*len(runs)),('successful_native_pairs',len(runs)),('native_comparisons',9*len(runs)),('source_C_admitted_members',2),('new_export_names',0),('runtime_target_callback_loads',target_loads),('runtime_target_task_loads',6*len(runs)),('tracked_task_IDs_reclaimed',6*len(runs)),('counted_state_checks_both_guests',checks),('checked_queries_during_control_both_guests',idle_total),('publication_probe_executions',probe_executions),('publication_probe_checks',probe_checks)]:add(kind='summary',metric=metric,value=num,detail='one source guest and selected native pairs; native/publication probes compare to separate native Linux; per-process versions share checked state throughout control work; no ordinary-call cost inference')
with a.out.open('w')as stream:
 writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps([v for v in rows if v['kind']in ['summary','control-path benefit']]))
