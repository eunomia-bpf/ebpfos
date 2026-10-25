#!/usr/bin/env python3
"""Check version engagement, shared state, fault ordering and paired loop timings."""
import argparse,csv,gzip,json,random,re,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-group-query-process-benefit-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');p.add_argument('--runs',nargs='+',default=['receipt','priced-1','priced-2']);p.add_argument('--phase-prefix',default='checked-');a=p.parse_args();r=a.raw
columns=['kind','run','arm','group','policy','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.decompress(p.read_bytes()).decode().splitlines()))
def interval(values):
 rng=random.Random(20261022);n=len(values);samples=sorted(statistics.median(rng.choices(values,k=n))for _ in range(5000));return samples[125],samples[4874]
names={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
previous=[label for label in ['receipt','priced-1','priced-2','final-receipt','final-priced-1','final-priced-2']if(r/label/'plan.json.gz').exists()]
for label in ['original','three','four']:
 summary=value(r/label/'summary.json.gz');assert summary['selected']==summary['compiled']==summary['admitted']==1
 verified=value(r/label/'verified.json.gz');assert len(verified)==1
 item=verified[0];v=item['verdict'];assert item['component_closure']and item['ready']and v['rc']==0 and v['own_body_verdict']=='admitted'and v['global_root_verified']and v['stock_verifier_attempted']
 processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',v['verifier_log']);assert processed
 for metric,num in [('emitted_instructions',v['load_instructions']),('verifier_processed_instructions',processed[-1]),('direct_global_functions',v['global_functions'])]:add(kind='source admission',version=label,metric=metric,value=num,detail='Linux getgroups; original ordered loop retained for all other list lengths; same L1 #6 and unchanged verifier limit')
source=value(r/'source-input.json.gz');assert source['new_function_names']==0 and source['shared_state_layout']=='unchanged'
all_queries=0;histories=0;timing={};observed=0
for label in a.runs:
 raw=r/(a.phase_prefix+label);plan=value(raw/'plan.json.gz');check_plan(plan,raw)
 reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];assert len(reply)==11 and all(v['errno']==0 for v in reply)
 for i in [1,2,3]:
  assert reply[i]['history_depth']==i and {t['function']for t in reply[i]['bindings']}==names and all(t['version']==i for t in reply[i]['bindings'])
  assert all(t['applied']and t['stage']=='current_image_verified'for t in reply[i]['functions'])
  add(kind='batch publication',run=label,version=i,metric='members',value=3,detail='getgroups variant plus unchanged shared-umask/private-personality exports; actual image type join and verifier admission before publication')
 assert reply[4]['differential']['equal']and reply[4]['children_drained']and reply[4]['wait_status']==0
 assert reply[4]['inherited_views']==[dict(history=i,bindings=reply[i]['bindings'])for i in [1,2,3]]
 assert reply[5]['bindings']==reply[2]['bindings']and reply[6]['bindings']==reply[1]['bindings']and reply[7]['bindings']==[]and reply[8]['history_depth']==0
 final=reply[10]['programs'];assert len(final)==9 and all(not v['resident']and v['lookup_errno']==-2 for v in final)
 assert len({v['program_id']for v in final})==9 and len(reply[9]['retired'])==9
 blocks,iterations=(4,100000)if label=='receipt'else(32,200000)
 identities={};queries={};measurements={}
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',run=label,arm=arm,metric='version',value=identity)
  summary=table(raw/arm/'groups.csv.gz');assert len(summary)==2
  for group,v in enumerate(summary):assert v==dict(group=str(group),blocks=str(blocks),policies='4',iterations=str(iterations),checks=str(2551+40*blocks),shared_fs='1',shared_groups='1',private_groups='1',errors='0')
  qrows=table(raw/arm/'group-queries.csv.gz');assert len(qrows)==6;queries[arm]=qrows;identities[arm]={int(v['group']):v['pid']for v in qrows}
  assert len(set(identities[arm].values()))==2
  for q in qrows:
   g,version=int(q['group']),int(q['version']);expected=75+(2 if version==g+1 else 0)+blocks*(iterations+2000)*(2 if version==g+1 else 1);assert int(q['queries'])==expected;all_queries+=expected
   add(kind='caller query count',run=label,arm=arm,group=g,version=version+1,metric='calls',value=expected,detail='75 untimed semantic queries per version plus two on the inherited shared group list for each selected distinct version; 2000 warmup calls per cell; repeated selection and file/state controls outside the timed loop')
  ms=table(raw/arm/'group-measurements.csv.gz');assert len(ms)==blocks*8;d={};measurements[arm]=d
  for v in ms:
   h={k:int(x)for k,x in v.items()};g,b,policy=h['group'],h['block'],h['policy'];assert 0<=g<2 and 0<=b<blocks and 0<=policy<4
   assert str(h['pid'])==identities[arm][g]and h['pgrp']==h['pid']and h['cpu']==g and h['version']==(g+1 if policy==3 else policy)
   assert h['iterations']==iterations and h['return_sum']==(g+3)*iterations and h['begin_ns']<h['end_ns'];assert(g,b,policy)not in d;d[g,b,policy]=h
   add(kind='query-loop sample',run=label,arm=arm,group=g,policy=policy,version=h['version']+1,metric='elapsed_ns',value=h['end_ns']-h['begin_ns'],detail='block='+str(b)+'; '+str(iterations)+' getgroups calls; selection, warmup, state/file checks and observers excluded from priced loops')
  for g in [0,1]:
   ordered=sorted((v for k,v in d.items()if k[0]==g),key=lambda v:v['begin_ns']);assert [(v['block'],v['policy'])for v in ordered]==[(b,((3-o if b&4 else o)+b)%4)for b in range(blocks)for o in range(4)]
  for b in range(blocks):
   for policy in range(4):
    one,two=d[0,b,policy],d[1,b,policy];assert max(one['begin_ns'],two['begin_ns'])<min(one['end_ns'],two['end_ns'])
    initial=(b*12+policy*3)&511;zero=one['mask_previous']==initial and two['mask_previous']==((initial+1)&511);first=two['mask_previous']==initial and one['mask_previous']==((initial+2)&511)
    assert zero!=first and one['mask_final']==two['mask_final']==((initial+(2 if zero else 1))&511);histories+=1
    for metric,num in [('aggregate_loop_ns',(one['end_ns']-one['begin_ns'])+(two['end_ns']-two['begin_ns'])),('pair_completion_ns',max(one['end_ns'],two['end_ns'])-min(one['begin_ns'],two['begin_ns']))]:
     timing[label,arm,metric,b,policy]=num;add(kind='paired timing sample',run=label,arm=arm,policy=policy,metric=metric,value=num,detail='block='+str(b)+'; aggregate is summed elapsed time of two co-running query loops; completion spans their earliest start and latest finish')
 if label=='receipt':
  counters=table(raw/'compiled/session-0/call-counts-pid.csv.gz');attachments=table(raw/'compiled/session-0/sample-attachments.csv.gz');assert len(attachments)==9 and all(v['rc']=='0'for v in attachments)and reply[9]['detached_observers']==9
  for q in queries['compiled']:
   g,version=int(q['group']),int(q['version']);selected=[v for v in counters if v['function']=='__x64_sys_getgroups'and v['tgid']==q['pid']and int(v['version'])==version+1];count=sum(int(v['calls'])for v in selected);assert count==int(q['queries']);observed+=count
   add(kind='observed query engagement',run=label,group=g,version=version+1,metric='calls',value=count,detail='exact per-PID and per-version count, including original, both uniform choices and per-group selection')
   cases=blocks*(2 if version==g+1 else 1)
   for function,expected in [('__x64_sys_umask',cases*(3 if g==0 else 1)),('__x64_sys_personality',cases+(version==2))]:
    actual=sum(int(v['calls'])for v in counters if v['function']==function and v['tgid']==q['pid']and int(v['version'])==version+1);assert actual==expected,(g,version,function,actual,expected)
    add(kind='observed state engagement',run=label,group=g,version=version+1,metric=function,value=actual,detail='shared mask exchanges/file-mode checks and private personality readbacks run on the same selected view')
 else:
  assert 'environment'not in plan['sessions'][0]and not any(k in plan['files']for k in ['sample.json','observer.o'])and not(raw/'compiled/session-0/sample-attachments.csv.gz').exists()
 for path in (raw/'compiled/session-0').glob('candidate*.exports.csv.gz'):
  log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert processed
  add(kind='runtime verifier load',run=label,metric='processed_instructions',value=processed[-1],detail=str(log))
 assert len(list((raw/'compiled/session-0').glob('candidate*.exports.csv.gz')))==9
 for arm in ['native','compiled']:
  if label=='receipt':continue
  for metric in ['aggregate_loop_ns','pair_completion_ns']:
   by={p:[timing[label,arm,metric,b,p]for b in range(blocks)]for p in range(4)};best=min(range(3),key=lambda p:statistics.median(by[p]));gains=[100*(x-y)/x for x,y in zip(by[best],by[3])];low,high=interval(gains)
   add(kind='current per-process benefit',run=label,arm=arm,policy=3,metric=metric+'_gain_percent',value=statistics.median(gains),low=low,high=high,detail='faster uniform policy='+str(best)+' (0 original,1 three-group,2 four-group);32 paired blocks; median paired percentages, deterministic 95% bootstrap interval; '+('current-image measured benefit'if low>0 else 'no positive benefit established'))
   for policy,values in by.items():add(kind='timing median',run=label,arm=arm,policy=policy,metric=metric,value=statistics.median(values),detail='32 blocks; same two process groups and same useful query count for every choice; native uses unchanged Linux for all labels')
   if metric=='aggregate_loop_ns':
    for policy,values in by.items():add(kind='absolute query timing',run=label,arm=arm,policy=policy,metric='ns_per_query',value=statistics.median(values)/(2*iterations),detail='median summed elapsed loop time divided by 400000 queries; includes the syscall and compiled/native body, not an isolated price for process version selection')
gaps=value(r/'overlap-counterexample.json.gz')if(r/'overlap-counterexample.json.gz').exists()else[]
for gap in gaps:add(kind='retained overlap counterexample',run='final-receipt',arm=gap['arm'],policy=gap['policy'],metric='late_start_after_peer_end_ns',value=max(gap['group0_begin'],gap['group1_begin'])-min(gap['group0_end'],gap['group1_end']),detail='block='+str(gap['block'])+'; successful native comparison, short native control interval lacked overlap; checked C uses a future launch deadline and longer receipt loop; same timed workload bodies')
for metric,num in [('KVM_boots',3+2*(len(previous)+len(a.runs))),('native_comparisons',len(previous)+len(a.runs)),('fresh_source_versions',3),('new_function_names',0),('total_runtime_verified_loads',9*(len(previous)+len(a.runs))),('total_tracked_ids_reclaimed',9*(len(previous)+len(a.runs))),('final_runtime_verified_loads',9*len(a.runs)),('final_tracked_ids_reclaimed',9*len(a.runs)),('final_shared_exchange_histories_both_guests',histories),('final_group_queries_both_guests',all_queries),('final_observed_group_queries',observed)]:add(kind='summary',metric=metric,value=num,detail='unchanged shared-state layouts; bounded semantic checks are not a general equivalence proof; ordinary-call overhead relative to native remains unisolated')
for label in previous:
 initial=r/label;check_plan(value(initial/'plan.json.gz'),initial)
 old=[json.loads(v)for v in gzip.decompress((initial/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];assert all(v['lookup_errno']==-2 for v in old[10]['programs'])and len(old[10]['programs'])==9
 add(kind='retained initial scope',run=label,metric='native_comparisons',value=1,detail='first pairs checked shared fs masks/private lists; final-prefix pairs added inherited shared group_info but one short observed interval did not overlap; checked-prefix pairs add a future deadline outside the clocks and longer observed samples; all raw output and earlier C/report/CSV retained')
 assert all(v['errno']==0 for v in old)and len(list((initial/'compiled/session-0').glob('candidate*.exports.csv.gz')))==9
 for metric,num in [('runtime_verified_loads',9),('tracked_ids_reclaimed',9)]:add(kind='retained initial scope',run=label,metric=metric,value=num,detail='successful original batch replies and final ENOENT for every tracked program; six earlier pairs contribute twelve of the twenty-one total KVM boots')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps([v for v in rows if v['kind']=='current per-process benefit']))
