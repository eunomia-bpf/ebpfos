#!/usr/bin/env python3
"""Check atomic exchange histories, version ownership and matched mapping benefit."""
import argparse,csv,gzip,importlib.util,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-racing-fs-batch-process-benefit-20261022-01/retry'));p.add_argument('--initial',type=Path,default=Path('results/rt-racing-fs-batch-process-benefit-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('batch_process_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('batch_process_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
benefit.report(r/'benefit',a.out,observed='receipt-observed',units=(32,400))
with a.out.open()as stream:rows=list(csv.DictReader(stream));columns=list(rows[0])
for row in rows:
 if row['metric']=='checked_queries':row['metric']='checked_page_reads'
 if row['metric']=='new_linked_names':row['value']='4';row['detail']='umask and personality plus two priority controls added to this mmap runtime; no whole-image coverage credit'
 row['detail']=row['detail'].replace('whole SQLite pair','whole page-scan and sparse-read pair')
def add(**values):rows.append({k:values.get(k,'')for k in columns})
pinned.shared_buffers(r/'benefit',add);pinned.pinned_pages(r/'benefit',add)
priority={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality'}
minimum={'__x64_sys_sched_get_priority_max':1792,'__x64_sys_sched_get_priority_min':1792,'__x64_sys_umask':448,'__x64_sys_personality':576}
comparisons=0
for label in ['receipt-observed','priced-1','priced-2']:
 raw=r/'benefit'/label;plan=value(raw/'plan.json.gz');check_plan(plan,raw);comparisons+=len(plan['compare'])
 replies=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
 assert all(v['errno']==0 for v in replies)
 position=value(r/'benefit'/(label+'-batch-position.json.gz'));assert position['count']==10 and position['after_count']==8 and position['publication_before_timed_work']is True and position['resident_through_timed_work']is True
 first=position['first'];before,linked,execution,replacement,replacement_execution,dual_execution,shared_execution,race_execution,job,held=replies[first:first+10]
 later=position['after_join'];retained,later_execution,rollback_original,restored_execution,restored,rollback,retired,after=replies[later:later+8]
 assert before['op']=='status'and before['bindings']==[]and before['history_depth']==0
 assert linked['op']=='link'and not linked['partial']and {v['function']for v in linked['functions']}==priority
 assert all(v['applied']and v['errno']==0 and v['stage']=='current_image_verified'for v in linked['functions'])
 assert {v['function']for v in linked['bindings']}==priority and all(v['version']==1 for v in linked['bindings'])
 assert replacement['op']=='link'and not replacement['partial']and all(v['applied']and v['stage']=='current_image_verified'and v['reason']=='replaced'for v in replacement['functions'])
 assert {v['function']for v in replacement['bindings']}==priority and all(v['version']==2 for v in replacement['bindings'])
 for v in [execution,replacement_execution,dual_execution,shared_execution,race_execution,later_execution,restored_execution]:assert v['op']=='exec'and v['children_drained']and v['wait_status']==0 and v['differential']['equal']is True
 assert job['op']=='job_status'and job['running']and job['pid']==next(v['pid']for v in replies if v['op']=='spawn')
 assert held['bindings']==retained['bindings']==replacement['bindings']and held['history_depth']==retained['history_depth']==2
 assert rollback_original['op']=='rollback'and rollback_original['bindings']==restored['bindings']==linked['bindings']and rollback_original['history_depth']==restored['history_depth']==1
 assert replies[later-1]['op']=='join'and replies[later-1]['children_drained']and replies[later-1]['pid']==job['pid']
 assert rollback['op']=='rollback'and rollback['bindings']==before['bindings']and rollback['history_depth']==before['history_depth']
 assert retired['op']=='retire'and {v['function']for v in retired['retired']}==priority and {v['candidate']for v in retired['retired']}==set(range(8,16))
 old={v['candidate']:v for v in before['programs']};new={v['candidate']:v for v in after['programs']};assert set(old)==set(range(8))and set(new)==set(range(16))
 assert all(v['lookup_errno']==0 for v in old.values())
 held_programs={v['candidate']:v for v in held['programs']};retained_programs={v['candidate']:v for v in retained['programs']}
 for i in range(8,16):
  assert held_programs[i]['program_id']==retained_programs[i]['program_id']and held_programs[i]['resident']and retained_programs[i]['resident']and held_programs[i]['lookup_errno']==retained_programs[i]['lookup_errno']==0
 assert all(held_programs[i]['program_id']!=held_programs[i+4]['program_id']for i in range(8,12))
 for i,v in new.items():assert v['resident']is False and(v['lookup_errno']==-2 if i>=8 else v['lookup_errno']in [0,-2])
 assert replies[first+10]['op']=='offer_view'and replies[first+10]['offered_view']['history']==0 and replies[first+10]['offered_view']['bindings']==[]
 native=benefit.table(raw,'native','priority.csv')
 for filename in ['priority.csv','priority-replacement.csv','priority-after.csv','priority-restored.csv']:assert benefit.table(raw,'compiled',filename)==native
 assert len(native)==64
 for i,v in enumerate(native):
  assert {k:x for k,x in v.items()if k!='state_checks'}==dict(case=str(i),policy_tests='14',checks='162',attribute_policies='3',normal_threads='1',worker_checks='6',errors='0')and int(v['state_checks'])>=20

 final=[v for v in replies if v['op']=='status'and'programs'in v][-1];assert len(final['programs'])==16 and all(not v['resident']and v['lookup_errno']==-2 for v in final['programs'])
 assert dual_execution['inherited_views']==[dict(history=1,bindings=linked['bindings']),dict(history=2,bindings=replacement['bindings'])]
 pair_ids=benefit.table(raw,'compiled','priority-pair-ids.csv');assert len(pair_ids)==2 and [v['group']for v in pair_ids]==['0','1']
 assert len({v['pid']for v in pair_ids})==2 and all(v['pid']!=v['pgrp']and v['orphan_before_calls']=='1'and int(v['begin_ns'])>=max(int(t['leader_reaped_ns'])for t in pair_ids)and v['offered_fds_closed']=='1'and v['exec_completed']=='1'and v['only_memory_fd']=='1'and v['errors']=='0'for v in pair_ids)
 for arm in ['native','compiled']:
  assert benefit.table(raw,arm,'dual-priority.csv')==[dict(groups='2',rounds_per_group='64',offered_fds_closed='1',exec_completed='1',only_memory_fd='1',leaders_reaped='2',orphan_callers='2',overlap='1',errors='0')]
  for group in [0,1]:assert benefit.table(raw,arm,'priority-pair-'+str(group)+'.csv')==native
  ids=benefit.table(raw,arm,'priority-pair-ids.csv');overlap=min(int(v['end_ns'])for v in ids)-max(int(v['begin_ns'])for v in ids);assert overlap>0
  add(kind='dual batch callers',run=label,arm=arm,metric='priority_workload_interval_overlap_ns',value=overlap,detail='two process groups; barrier-delimited call workloads; not proof that BPF instructions ran simultaneously')
 for arm in ['native','compiled']:
  filenames=['priority.csv','priority-pair-0.csv','priority-pair-1.csv']if arm=='native'else['priority.csv','priority-replacement.csv','priority-after.csv','priority-restored.csv','priority-pair-0.csv','priority-pair-1.csv']
  tables=[benefit.table(raw,arm,name)for name in filenames]
  assert all(t==native for t in tables)
  add(kind='shared fs and private task state',run=label,arm=arm,metric='checked_rounds',value=sum(len(t)for t in tables),detail='each round checks raw/libc umask exchange, actual file modes before/in/after a pthread, shared fs mask, private thread personality and restoration')
  add(kind='shared fs and private task state',run=label,arm=arm,metric='state_checks',value=sum(int(v['state_checks'])for t in tables for v in t),detail='native-equivalent output; state effects checked inside real callers; probes outside measured page work')
 assert shared_execution['inherited_views']==[dict(history=1,bindings=linked['bindings']),dict(history=2,bindings=replacement['bindings'])]
 shared_ids=benefit.table(raw,'compiled','shared-fs-ids.csv');assert len(shared_ids)==2 and [v['group']for v in shared_ids]==['0','1']
 assert len({v['pid']for v in shared_ids})==2 and all(v['pid']==v['pgrp']and v['offered_fds_closed']=='1'and v['errors']=='0'for v in shared_ids)and len({v['original_mask']for v in shared_ids})==1
 native_shared=benefit.table(raw,'native','shared-fs.csv');assert benefit.table(raw,'compiled','shared-fs.csv')==native_shared and len(native_shared)==2
 for group,v in enumerate(native_shared):assert v['group']==str(group)and v['rounds']=='64'and v['files_checked']==str(128 if group==0 else 192)and v['shared_fs']==v['private_task']=='1'and v['errors']=='0'and int(v['state_checks'])>100
 for arm in ['native','compiled']:
  ids=benefit.table(raw,arm,'shared-fs-ids.csv');overlap=min(int(v['end_ns'])for v in ids)-max(int(v['begin_ns'])for v in ids);assert overlap>0
  add(kind='cross-process fs state',run=label,arm=arm,metric='workload_interval_overlap_ns',value=overlap,detail='two separate process groups and address spaces share fs_struct with CLONE_FS; barrier-delimited workload interval')
  add(kind='cross-process fs state',run=label,arm=arm,metric='shared_fs_transactions',value=64,detail='version 1 writes umask; version 2 creates a file with that mask and writes another; version 1 consumes it and restores the original; personality stays private')
  add(kind='cross-process fs state',run=label,arm=arm,metric='files_created_with_expected_modes',value=sum(int(v['files_checked'])for v in native_shared),detail='each group consumes the other version’s umask; parent restoration checked separately')
  add(kind='cross-process fs state',run=label,arm=arm,metric='state_checks',value=sum(int(v['state_checks'])for v in native_shared),detail='two group rows; upper umask bits clipped; independent task personality; parent restoration checked separately')
 assert race_execution['inherited_views']==[dict(history=1,bindings=linked['bindings']),dict(history=2,bindings=replacement['bindings'])]
 race_ids=benefit.table(raw,'compiled','shared-race-ids.csv');assert len(race_ids)==2 and [v['group']for v in race_ids]==['0','1']
 assert len({v['pid']for v in race_ids})==2 and all(v['pid']==v['pgrp']and v['cpu']==v['group']and v['offered_fds_closed']=='1'and v['errors']=='0'for v in race_ids)
 native_race=benefit.table(raw,'native','shared-race.csv');assert benefit.table(raw,'compiled','shared-race.csv')==native_race and len(native_race)==2
 for group,v in enumerate(native_race):assert v['group']==str(group)and v['rounds']==v['exchanges']==v['files_checked']=='512'and v['shared_fs']==v['private_task']=='1'and v['errors']=='0'and int(v['state_checks'])>5000
 for arm in ['native','compiled']:
  histories=benefit.table(raw,arm,'shared-race-history.csv');assert len(histories)==512
  orders=[0,0];overlapping=0
  for round,h in enumerate(histories):
   h={k:int(v)for k,v in h.items()};initial=(round*3)&511;written=[(initial+1)&511,(initial+2)&511]
   assert h['round']==round and h['initial']==initial and [h['written_0'],h['written_1']]==written
   first_zero=h['previous_0']==initial and h['previous_1']==written[0];first_one=h['previous_1']==initial and h['previous_0']==written[1]
   assert first_zero!=first_one and h['final_mask']==written[1 if first_zero else 0]
   assert h['begin_0']<=h['end_0']and h['begin_1']<=h['end_1'];orders[0 if first_zero else 1]+=1
   overlapping+=min(h['end_0'],h['end_1'])>max(h['begin_0'],h['begin_1'])
  assert overlapping>0 and all(orders)
  for group,count in enumerate(orders):add(kind='racing shared fs',run=label,arm=arm,group=group,metric='first_exchange_histories',value=count,detail='two distinct writes plus one initial value; returned masks and final file modes permit exactly one atomic exchange order; high input bits clipped')
  add(kind='racing shared fs',run=label,arm=arm,metric='overlapping_call_intervals',value=overlapping,detail='two groups pinned to CPU 0/1; monotonic timestamps bracket each syscall; does not prove simultaneous BPF instructions')
  add(kind='racing shared fs',run=label,arm=arm,metric='checked_exchange_pairs',value=512,detail='both old values and final mask checked; separate address spaces share fs_struct; barrier protects setup and validation, not competing exchanges')
  add(kind='racing shared fs',run=label,arm=arm,metric='files_created_with_expected_final_mask',value=1024,detail='both groups create a separate file after the racing pair; parent original-mask restoration checked separately')
  add(kind='racing shared fs',run=label,arm=arm,metric='state_checks',value=sum(int(v['state_checks'])for v in native_race),detail='both groups validate exchange results, final file modes, assigned CPU and private personality; shared umask restoration checked')
 lifecycle=list(csv.reader(gzip.decompress((raw/'compiled/session-0/workload-lifecycle.csv.gz').read_bytes()).decode().splitlines()))
 assert all(any(v[0]=='descendant-reaped'and v[1]==p['pid']and v[2]=='0'and v[3]=='0'for v in lifecycle)for p in pair_ids)
 add(kind='orphan caller lifecycle',run=label,metric='orphan_callers_drained_after_successful_work',value=2,detail='both original leaders waitpid-reaped before either call interval; inherited process groups and task versions persist; isolated runtime supervisor reaps both successful orphan callers')
 add(kind='dual batch callers',run=label,metric='groups_retaining_versions_after_exec_and_leader_reap',value=2,detail='framework hands off history 1 and current 2; each caller initializes selection before exec; resumed leader forks and exits; orphan caller waits for both leaders to be reaped and has only a reporting descriptor; outputs equal native; probes precede timed page work')
 add(kind='replacement batch',run=label,metric='batch_programs_retained_across_all_timed_cells',value=8,detail='two separately verified batches; replacement selected across timed work and called after join; rollback restores exact original bindings and caller results; final rollback reclaims both')
 named=[]
 for path in(raw/'compiled/session-0').glob('candidate*.exports.csv.gz'):
  exports=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));names={v['function']for v in exports}&priority
  if not names:continue
  assert len(names)==1;function=next(iter(names));named.append(function)
  log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));text=gzip.decompress(log.read_bytes()).decode();m=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert m
  add(kind='fresh batch',run=label,metric=function+'_verified_instructions',value=m[1],detail='real named load; unchanged verifier limit; evidence='+str(log))
 assert set(named)==priority and len(named)==8 and all(named.count(f)==2 for f in priority)
 if label=='receipt-observed':
  counts=benefit.table(raw,'compiled','session-0/call-counts.csv');actual=[v for v in counts if v['function']in priority];assert {v['function']for v in actual}==priority and {v['version']for v in actual}=={'1','2'}
  for function in sorted(priority):
   calls=sum(int(v['calls'])for v in actual if v['function']==function);assert calls>=minimum[function]*6
   for version in ['1','2']:
    version_calls=sum(int(v['calls'])for v in actual if v['function']==function and v['version']==version);assert version_calls>=minimum[function]*3
    add(kind='batch version execution',run=label,cell='version-'+version,metric=function+'_observed_entries',value=version_calls,detail='CPU shards summed; version 1 before replacement, in executed group 0 and after rollback; version 2 in executed group 1 and before/after measured page work; checked caller TGIDs')
   add(kind='fresh batch',run=label,metric=function+'_observed_entries',value=calls,detail='all_CPU_rows_summed_including_zero_shards; raw/libc queries, pthread attributes and 384 real worker threads; priority checks and publication outside timed page work; observers absent in priced runs')
  add(kind='counter readback',metric='CPU_counter_rows_summed',value=len(actual),detail='raw observed counter table has one row per function and CPU; CPU shards include zeros; evidence='+str(raw/'compiled/session-0/call-counts.csv.gz'))
  per_pid=benefit.table(raw,'compiled','session-0/call-counts-pid.csv');allowed={'1':{execution['pid'],restored_execution['pid'],int(pair_ids[0]['pid']),int(shared_ids[0]['pid']),int(race_ids[0]['pid'])},'2':{replacement_execution['pid'],later_execution['pid'],int(pair_ids[1]['pid']),int(shared_ids[1]['pid']),int(race_ids[1]['pid'])}};assert all(int(v['tgid'])in allowed[v['version']]for v in per_pid if v['function']in priority)
  for group in [0,1]:
   for function in sorted(priority):
    entries=sum(int(v['calls'])for v in per_pid if v['function']==function and v['version']==str(group+1)and v['tgid']==pair_ids[group]['pid']);assert entries>=minimum[function]
    add(kind='dual batch caller entries',run=label,group=group,cell='version-'+str(group+1),metric=function,value=entries,detail='TGID='+pair_ids[group]['pid']+'; all thread rows summed; no entries from this group reach the other version; exec completed, original leaders reaped and every runtime descriptor closed before orphan workload')
 if label=='receipt-observed':
  for group in [0,1]:
   for function,minimum_calls in [('__x64_sys_umask',128 if group==0 else 64),('__x64_sys_personality',128 if group==0 else 256)]:
    calls=[v for v in per_pid if v['function']==function and v['tgid']==shared_ids[group]['pid']];assert {v['version']for v in calls}=={str(group+1)}
    count=sum(int(v['calls'])for v in calls);assert count>=minimum_calls
    add(kind='shared fs caller entries',run=label,group=group,cell='version-'+str(group+1),metric=function,value=count,detail='actual group TGID='+shared_ids[group]['pid']+'; all thread rows summed; only assigned version reached')
 if label=='receipt-observed':
  for group in [0,1]:
   for function,minimum_calls in [('__x64_sys_umask',1025 if group==0 else 512),('__x64_sys_personality',1027)]:
    calls=[v for v in per_pid if v['function']==function and v['tgid']==race_ids[group]['pid']];assert {v['version']for v in calls}=={str(group+1)}
    count=sum(int(v['calls'])for v in calls);assert count==minimum_calls
    add(kind='racing shared fs entries',run=label,group=group,cell='version-'+str(group+1),metric=function,value=count,detail='actual TGID='+race_ids[group]['pid']+'; all thread rows summed; only assigned version reached; includes setup and restoration')
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#7 SMP PREEMPT'in identity
  add(kind='executed kernel',run=label,arm=arm,metric='version',value=identity)
 add(kind='fresh batch',run=label,metric='verified_export_loads_published_and_reclaimed',value=8,detail='two mapping groups retain versions 3/4; mapping producer FDs already closed; both four-function batches stay resident across timed work; replacement called after join and original after exact rollback')
 assert len(plan['compare'])==60
assert comparisons==180
for label in ['priced-1','priced-2']:
 uniform=min((v for v in rows if v['kind']=='joint completion'and v['run']==label and v['arm']=='compiled'and v['cell']in ['unchanged','eager']and v['metric']=='median_ns'),key=lambda v:float(v['value']))['cell']
 row=next(v for v in rows if v['kind']=='mixed comparison'and v['run']==label and v['metric']=='paired_ratio_median'and v['baseline']==uniform)
 add(kind='current per-process benefit',run=label,arm='compiled',cell='per-process',baseline=uniform,metric='paired_completion_gain_percent',value=100*(1-float(row['value'])),low=100*(1-float(row['high'])),high=100*(1-float(row['low'])),detail='32 matched blocks; 95pct paired bootstrap interval; faster uniform compiled version; publication before timed work; replacement batch stays selected and original stays in history; priority callers outside timing')
 print(json.dumps(dict(run=label,gain_percent=100*(1-float(row['value'])),low=100*(1-float(row['high'])),high=100*(1-float(row['low'])))))
source=value(r/'source-input.json.gz');assert source['prepared_here']is False and source['entries']==4
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==priority
for key,number in [('native_comparisons',comparisons),('KVM_boots',6),('previously_admitted_source_entries_reverified',4),('component_programs_reclaimed_per_guest',16)]:add(kind='combined summary',metric='corrected_'+key,value=number,detail='three separate native/compiled pairs; every named publication load verified here; source compilation and first admission belong to preceding source batch')
add(kind='source input',metric='borrowed_admitted_entries',value=4,detail='evidence='+str(r/'source-input.json.gz')+'; no new source guest and no whole-image claim')
initial_comparisons=0
for label in ['receipt-observed','priced-1','priced-2']:
 raw=a.initial/'benefit'/label;plan=value(raw/'plan.json.gz');check_plan(plan,raw);initial_comparisons+=len(plan['compare'])
 receipts=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];assert all(v['errno']==0 for v in receipts)
 final=next(v for v in reversed(receipts)if v['op']=='status'and'programs'in v);assert len(final['programs'])==16 and all(not v['resident']and v['lookup_errno']==-2 for v in final['programs'])
 for arm in ['native','compiled']:
  hs=benefit.table(raw,arm,'shared-race-history.csv');assert len(hs)==512
  orders=[0,0];overlapping=0
  for v in hs:
   h={k:int(x)for k,x in v.items()};zero=h['previous_0']==h['initial']and h['previous_1']==h['written_0'];one=h['previous_1']==h['initial']and h['previous_0']==h['written_1']
   assert zero!=one and h['final_mask']==h['written_1'if zero else'written_0'];orders[0 if zero else 1]+=1
   overlapping+=min(h['end_0'],h['end_1'])>max(h['begin_0'],h['begin_1'])
  if label=='receipt-observed':assert overlapping==0
  add(kind='initial coverage gap',run=label,arm=arm,metric='valid_atomic_exchange_histories',value=512,detail='futex barrier before competing calls; native-equivalent state results but initial observed pair has no overlapping call intervals; outputs retained')
  add(kind='initial coverage gap',run=label,arm=arm,metric='overlapping_call_intervals',value=overlapping,detail='repaired by spin rendezvous and a shared one-millisecond monotonic launch deadline; no component body or verifier change')
assert initial_comparisons==180
counterexample=value(a.initial/'probe-counterexample.json.gz');assert counterexample['kind']=='coverage_gap'and all(v['overlapping_intervals']==0 for v in counterexample['rows'])
for key,number in [('initial_KVM_boots',6),('initial_native_comparisons',initial_comparisons),('total_KVM_boots',12),('total_native_comparisons',comparisons+initial_comparisons)]:add(kind='combined summary',metric=key,value=number,detail='initial six boots retain the coverage gap; corrected six boots require actual overlapping call brackets in every native/compiled guest')
with a.out.open('w')as stream:
 writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
