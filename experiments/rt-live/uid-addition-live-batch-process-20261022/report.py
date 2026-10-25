#!/usr/bin/env python3
"""Check fresh user-identity admission, atomic addition and immutable running views."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-uid-addition-live-batch-process-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();r=a.raw;raw=r/'retry'
columns=['kind','arm','group','function','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()))
base_functions={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu'};fresh={'__x64_sys_getuid','__x64_sys_geteuid'};functions=base_functions|fresh
source=value(r/'source-input.json.gz');assert source['new_entries']==2 and source['borrowed_entries']==7
assert {v['function']for v in value(r/'functions.json.gz')if v['status']=='emitted'}==functions
phase=r/'matched-source-pipeline';assert value(phase/'summary.json.gz')==dict(selected=2,compiled=2,admitted=2)
verified=value(phase/'verified.json.gz');assert len(verified)==2 and {v['function']for v in verified}==fresh
assert len(list((phase/'verify/kvm').glob('*.serial.gz')))==1
for v in verified:
 verdict=v['verdict'];assert v['ready']and verdict['rc']==0 and verdict['global_root_verified']and verdict['admitted']and verdict['stock_verifier_attempted']and verdict['own_body_verdict']=='admitted'and verdict['global_functions']==2
 for key in ['load_instructions','global_functions']:add(kind='fresh source admission',function=v['function'],metric=key,value=verdict[key],detail='two selected Linux source roots; own body admitted; unchanged verifier instruction limit; evidence='+str(phase/'verified.json.gz'))
assert {v['function']for v in value(r/'fresh-functions.json.gz')if v['status']=='emitted'}==fresh
initial_run=r/'matched';initial_plan=value(initial_run/'plan.json.gz');assert len(initial_plan['compare'])==9
initial_reply=[json.loads(v)for v in gzip.decompress((initial_run/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];assert len(initial_reply)==32
initial_positions=value(r/'initial-positions.json.gz');assert initial_reply[initial_positions['foreground-restored']]['errno']==-10 and initial_reply[initial_positions['foreground-restored']]['wait_status']==512
assert 'shared race line=271'in gzip.decompress((initial_run/'compiled/session-0/stderr.gz').read_bytes()).decode()
for comparison in initial_plan['compare']:
 equal=table(initial_run/'native'/(comparison['native']+'.gz'))==table(initial_run/'compiled'/(comparison['compiled']+'.gz'))
 assert equal==(comparison['compiled']!='foreground-restored.csv')
 add(kind='initial alias fixture',metric=comparison['compiled']+'_native_equal',value=int(equal),detail='initial fixture rejects aliased offered view slots; fixed by accepting shared descriptor and closing each distinct descriptor once; initial pair retained')
assert len(initial_reply[-1]['programs'])==19 and all(not v['resident']and v['lookup_errno']==-2 for v in initial_reply[-1]['programs'])
plan=value(raw/'plan.json.gz');check_plan(plan,raw);assert len(plan['compare'])==9
reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];position=value(r/'positions.json.gz');assert len(reply)==len(position)==32 and set(position.values())==set(range(len(reply)))
def at(label):return reply[position[label]]
assert all(v['errno']==(-125 if i==position['refused']else 0)for i,v in enumerate(reply))
assert at('empty')['bindings']==[]and at('empty')['history_depth']==0
for version,label in [(1,'first'),(2,'second')]:
 v=at(label);assert v['op']=='link'and not v['partial']and v['history_depth']==version and {t['function']for t in v['bindings']}==base_functions and all(t['version']==version for t in v['bindings'])
 assert all(t['applied']and t['stage']=='current_image_verified'and t['errno']==0 for t in v['functions'])
refused=at('refused');assert refused['bindings']==at('second')['bindings']and refused['history_depth']==2 and refused['partial']is False
assert {v['function']for v in refused['functions']}==fresh and all(v['applied']is False for v in refused['functions'])
for receipt in refused['functions']:
 wrong=receipt['function']=='__x64_sys_geteuid';assert receipt['errno']==(-91 if wrong else -125)and receipt['stage']==('program_load'if wrong else 'current_image_verified')and receipt['reason']==('entry_check'if wrong else 'component_incomplete')
 add(kind='rejected addition',function=receipt['function'],metric='errno',value=receipt['errno'],detail='bindings and history preserved; stage='+receipt['stage']+'; reason='+receipt['reason'])
assert {v['candidate']for v in at('retire-cold')['retired']}=={14}
assert at('cold-gone')['bindings']==at('second')['bindings']and at('cold-gone')['history_depth']==2 and len(at('cold-gone')['programs'])==15
assert next(v for v in at('cold-gone')['programs']if v['candidate']==14)['lookup_errno']==-2
for history,label in [(3,'added'),(4,'replaced')]:
 v=at(label);assert v['op']=='link'and v['history_depth']==history and {t['function']for t in v['bindings']}==functions and not v['partial']
 assert all(t['applied']and t['stage']=='current_image_verified'and t['errno']==0 for t in v['functions'])and {t['function']for t in v['functions']}==fresh
 for t in v['bindings']:assert t['version']==(2 if t['function']in base_functions else history-1 if t['function']=='__x64_sys_getuid'else history-2)
added={v['function']:v['version']for v in at('added')['bindings']};replaced={v['function']:v['version']for v in at('replaced')['bindings']}
spawn=at('background');assert spawn['inherited_views']==[dict(history=1,bindings=at('first')['bindings']),dict(history=2,bindings=at('second')['bindings'])]
assert at('foreground')['inherited_views']==[dict(history=3,bindings=at('added')['bindings']),dict(history=4,bindings=at('replaced')['bindings'])]
assert at('foreground-restored')['inherited_views']==[dict(history=3,bindings=at('added')['bindings'])]*2
for label in ['foreground','foreground-restored','priority']:
 v=at(label);assert v['children_drained']and v['wait_status']==0 and v['differential']['equal']
tags=['before','refused','cold-retired','published','restored']
for tag in tags:
 v=at('snapshot-'+tag);assert v['children_drained']and v['wait_status']==0 and v['differential']['equal']
 v=at('running-'+tag);assert v['running']and v['pid']==spawn['pid']
assert at('restore')['bindings']==at('added')['bindings']and at('restore')['history_depth']==3
assert {v['candidate']for v in at('retire-replacement')['retired']}=={17,18}
held=at('replacement-gone');assert len(held['programs'])==19 and held['bindings']==at('added')['bindings']and held['history_depth']==3
for v in held['programs']:
 gone=v['candidate']in [14,17,18];assert v['resident']is not gone and v['lookup_errno']==(-2 if gone else 0)
assert at('joined')['children_drained']and at('joined')['wait_status']==0 and at('joined')['pid']==spawn['pid']
assert at('remove-addition')['bindings']==at('second')['bindings']and at('remove-addition')['history_depth']==2
assert {v['candidate']for v in at('retire-addition')['retired']}=={15,16}
assert at('restore-first')['bindings']==at('first')['bindings']and at('restore-first')['history_depth']==1
assert at('restore-empty')['bindings']==[]and at('restore-empty')['history_depth']==0
assert {v['candidate']for v in at('retire-all')['retired']}==set(range(14))
final=at('final');assert len(final['programs'])==19 and len({v['program_id']for v in final['programs']})==19 and all(not v['resident']and v['lookup_errno']==-2 for v in final['programs'])
for mode in ['live','foreground','foreground-restored','priority']:assert table(raw/'compiled'/(mode+'.csv.gz'))==table(raw/'native'/(mode+'.csv.gz'))
assert len(table(raw/'native/priority.csv.gz'))==64
ids_by={};total_pairs=0;total_overlap=0
for arm in ['native','compiled']:
 identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',arm=arm,metric='version',value=identity)
 for mode,prefix,rounds,versions in [('live','live-race',8192,[1,2]),('foreground','uid-race',512,['UID history 3','UID history 4']),('foreground-restored','uid-restored',512,['UID history 3','UID history 3'])]:
  ids=table(raw/arm/(prefix+'-ids.csv.gz'));ids_by[(arm,mode)]=ids
  assert len(ids)==2 and [v['group']for v in ids]==['0','1']and len({v['pid']for v in ids})==2 and all(v['pid']==v['pgrp']and v['cpu']==v['group']and v['offered_fds_closed']=='1'and v['errors']=='0'for v in ids)
  output=table(raw/arm/(mode+'.csv.gz'));assert len(output)==2
  for group,v in enumerate(output):assert v['group']==str(group)and v['rounds']==v['exchanges']==v['files_checked']==str(rounds)and v['cpu_queries']==str(2*rounds+15)and v['shared_fs']==v['private_task']=='1'and v['errors']=='0'
  histories=table(raw/arm/(prefix+'-history.csv.gz'));assert len(histories)==rounds;orders=[0,0];overlap=0
  for index,v in enumerate(histories):
   h={k:int(x)for k,x in v.items()};initial=(3*index)&511;written=[(initial+1)&511,(initial+2)&511];assert h['round']==index and h['initial']==initial and [h['written_0'],h['written_1']]==written
   zero=h['previous_0']==initial and h['previous_1']==written[0];one=h['previous_1']==initial and h['previous_0']==written[1];assert zero!=one and h['final_mask']==written[1 if zero else 0];orders[0 if zero else 1]+=1
   assert h['begin_0']<=h['end_0']and h['begin_1']<=h['end_1'];overlap+=min(h['end_0'],h['end_1'])>max(h['begin_0'],h['begin_1'])
  assert all(orders)and overlap>0;total_pairs+=rounds;total_overlap+=overlap
  for group,count in enumerate(orders):add(kind=mode+' shared state',arm=arm,group=group,version=versions[group],metric='first_exchange_histories',value=count,detail='actual group identity retained; private GIDs/personality and shared fs mask checked; added views also check nonzero real UIDs and restored credentials; file mode and group owner agree with separate native Linux')
  for key,num in [('checked_exchange_pairs',rounds),('final_file_modes_and_group_owners',2*rounds),('cpu_output_queries',sum(int(v['cpu_queries'])for v in output)),('state_checks',sum(int(v['state_checks'])for v in output)),('overlapping_call_intervals',overlap)]:add(kind=mode+' shared state',arm=arm,metric=key,value=num,detail='syscall brackets show opportunities for interleaving; no instruction-level switch-overlap proof or ordinary-call price')
 previous=0;previous_time=0
 for tag in tags:
  status=table(raw/arm/('snapshot-'+tag+'.csv.gz'));assert status==[dict(stage=tag,groups='2',progress='1',errors='0')]
  records=table(raw/arm/('live-'+tag+'-progress.csv.gz'));assert len(records)==1;v=records[0];before,after=int(v['rounds_before']),int(v['rounds_after']);begin,end=int(v['begin_ns']),int(v['end_ns'])
  assert v['stage']==tag and v['errors']=='0'and [v['pid_0'],v['pid_1']]==[t['pid']for t in ids_by[(arm,'live')]]and previous<=before and before+16<=after<8192 and previous_time<=begin<end
  previous,previous_time=after,end
  for key,num in [('completed_rounds_before',before),('completed_rounds_after',after),('begin_ns',begin),('end_ns',end)]:add(kind='live boundary '+tag,arm=arm,metric=key,value=num,detail='markers bracket UID batch refusal, unpublished candidate reclamation, fresh publication and rollback; original groups continue without being parked')
assert total_pairs==18432
for arm in ['native','compiled']:
 for prefix in ['uid-race','uid-restored']:
  records=table(raw/arm/(prefix+'-uids.csv.gz'));assert len(records)==2
  for group,v in enumerate(records):
   assert v==dict(group=str(group),real_uid=str(3001+group),effective_uid='0',restored_real_uid='0',restored_effective_uid='0',errors='0')
   add(kind=prefix+' user state',arm=arm,group=group,metric='real_uid',value=v['real_uid'],detail='effective UID stays zero; restored real/effective IDs zero; file owner checked separately against effective UID; distinct real UIDs exercise live task credentials')
counts=table(raw/'compiled/session-0/call-counts.csv.gz');assert {v['function']for v in counts}==functions
for function in sorted(functions):
 for version in sorted({v['version']for v in counts if v['function']==function}):
  calls=sum(int(v['calls'])for v in counts if v['function']==function and v['version']==version);add(kind='compiled entries',function=function,version=version,metric='calls',value=calls,detail='all CPU shards summed, including zero shards; retired counter maps retained for final readback')
cold=[v for v in counts if v['function']=='__x64_sys_getuid'and v['version']=='1'];assert cold and sum(int(v['calls'])for v in cold)==0
add(kind='unpublished addition',function='__x64_sys_getuid',version=1,metric='calls',value=0,detail='verified member reclaimed before correct retry; no entry selected')
per_pid=table(raw/'compiled/session-0/call-counts-pid.csv.gz')
for mode,rounds,versions in [('live',8192,[{n:1 for n in base_functions},{n:2 for n in base_functions}]),('foreground',512,[added,replaced]),('foreground-restored',512,[added,added])]:
 for group in [0,1]:
  tgid=ids_by[('compiled',mode)][group]['pid']
  if mode=='live':assert not any(v['function']in fresh and v['tgid']==tgid and int(v['calls'])for v in per_pid)
  expected_counts=[('__x64_sys_getcpu',2*rounds+15),('__x64_sys_getgid',4*rounds+4),('__x64_sys_getegid',4*rounds+4),('__x64_sys_personality',2*rounds+3),('__x64_sys_umask',2*rounds+1 if group==0 else rounds)]
  if mode!='live':expected_counts +=[(n,4*rounds+6)for n in sorted(fresh)]
  for function,expected in expected_counts:
   selected=[v for v in per_pid if v['function']==function and v['tgid']==tgid];version=versions[group][function];assert {v['version']for v in selected}=={str(version)};calls=sum(int(v['calls'])for v in selected);assert calls==expected,(mode,group,function,calls,expected)
   add(kind=mode+' version entries',group=group,function=function,version=version,metric='calls',value=calls,detail='TGID='+tgid+'; exact assigned version; original views unchanged during late addition, replacement and rollback')
named=[]
for path in [*(raw/'compiled/session-0').glob('candidate*.exports.csv.gz'),*(initial_run/'compiled/session-0').glob('candidate*.exports.csv.gz')]:
 names={v['function']for v in table(path)}&functions
 if not names:continue
 assert len(names)==1;function=next(iter(names));named.append(function);log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));m=re.search(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert m
 add(kind='named publication load',function=function,metric='verified_instructions',value=m[1],detail='unchanged verifier instruction limit; evidence='+str(log))
assert len(named)==38 and all(named.count(n)==4 for n in base_functions)and named.count('__x64_sys_getuid')==6 and named.count('__x64_sys_geteuid')==4
unmatched=[]
for log in [*(raw/'compiled/session-0').glob('candidate*.verifier.gz'),*(initial_run/'compiled/session-0').glob('candidate*.verifier.gz')]:
 if log.with_name(log.name.replace('.verifier.gz','.exports.csv.gz')).exists():continue
 text=gzip.decompress(log.read_bytes()).decode()
 if "('__x64_sys_getgid') is safe"not in text:continue
 loads=table(log.with_name(log.name.replace('.verifier.gz','.load-attempts.csv.gz')));assert len(loads)==1 and loads[0]['load_rc']=='0'and int(loads[0]['program_fd'])>=0
 m=re.search(r'processed (\d+) insns \(limit 1000000\)',text);assert m;unmatched.append(log)
 add(kind='wrong export object',function='__x64_sys_getgid',metric='verified_instructions',value=m[1],detail='valid getter verifies; requested geteuid symbol absent; whole addition refused after entry check; evidence='+str(log))
assert len(unmatched)==2
original={v['function']:v for v in value(r/'functions.json.gz')};bad={v['function']:v for v in value(r/'incomplete-functions.json.gz')};assert set(bad)==fresh
for function in fresh:
 expected=dict(original[function])
 if function=='__x64_sys_geteuid':expected.update({k:original['__x64_sys_getgid'][k]for k in ['object','fields']})
 assert bad[function]==expected

previous=here.parent/'racing-fs-batch-process-benefit-20261022/results.csv'
with previous.open()as stream:old=list(csv.DictReader(stream))
for v in old:
 if v['kind']=='current per-process benefit'and v['metric']=='paired_completion_gain_percent':add(kind='earlier mapping benefit',metric=v['run'],value=v['value'],low=v['low'],high=v['high'],detail='previous L1#7 result; faster uniform compiled baseline,32 matched blocks; not rerun or combined with this L1#6 source batch; evidence='+str(previous))
for key,num in [('KVM_boots',5),('corrected_native_comparisons',9),('initial_native_comparisons_passed',8),('initial_native_comparisons_failed',1),('fresh_source_entries_admitted',2),('borrowed_source_entries',7),('named_publication_loads_both_pairs',38),('all_verified_publication_loads_both_pairs',40),('tracked_program_ids_reclaimed',19),('checked_exchange_pairs',total_pairs),('overlapping_call_intervals',total_overlap),('compiled_entries',sum(int(v['calls'])for v in counts))]:add(kind='summary',metric=key,value=num,detail='one two-root source verification boot and initial/corrected L1#6 native/compiled pairs; state and call totals describe corrected pair; no new function-name or whole-image coverage claim')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps(dict(KVM_boots=5,corrected_native_comparisons=9,initial_native_matches=8,initial_alias_fixture_failures=1,fresh_source_entries=2,exchange_pairs=total_pairs,compiled_entries=sum(int(v['calls'])for v in counts),all_program_ids_reclaimed=19)))
