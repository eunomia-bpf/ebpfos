#!/usr/bin/env python3
"""Check version engagement, shared state, fault ordering and paired loop timings."""
import argparse,csv,gzip,json,random,re,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-group-query-changing-credentials-20261022-01'));p.add_argument('--out',type=Path,default=here/'results.csv');p.add_argument('--runs',nargs='+',default=['receipt','priced-1','priced-2']);p.add_argument('--phase-prefix',default='matched-');a=p.parse_args();r=a.raw
columns=['kind','run','arm','group','policy','version','metric','value','low','high','detail'];rows=[]
def add(**kw):rows.append({k:kw.get(k,'')for k in columns})
def value(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.decompress(p.read_bytes()).decode().splitlines()))
def interval(values):
 rng=random.Random(20261022);n=len(values);samples=sorted(statistics.median(rng.choices(values,k=n))for _ in range(5000));return samples[125],samples[4874]
names={'__x64_sys_getgroups','__x64_sys_umask','__x64_sys_personality'}
for label in ['original','three','four','both-fixed']:
 summary=value(r/label/'summary.json.gz');assert summary['selected']==summary['compiled']==summary['admitted']==1
 verified=value(r/label/'verified.json.gz');assert len(verified)==1
 item=verified[0];v=item['verdict'];assert item['component_closure']and item['ready']and v['rc']==0 and v['own_body_verdict']=='admitted'and v['global_root_verified']and v['stock_verifier_attempted']
 processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',v['verifier_log']);assert processed
 for metric,num in [('emitted_instructions',v['load_instructions']),('verifier_processed_instructions',processed[-1]),('direct_global_functions',v['global_functions'])]:add(kind='source admission',version=label,metric=metric,value=num,detail='Linux getgroups; original ordered loop retained for all other list lengths; same L1 #6 and unchanged verifier limit')
source=value(r/'source-input.json.gz');assert source['new_function_names']==0 and source['shared_state_layout']=='unchanged'
all_queries=0;histories=0;timing={};observed=0
for label in a.runs:
 raw=r/(a.phase_prefix+label);plan=value(raw/'plan.json.gz');check_plan(plan,raw)
 reply=[json.loads(v)for v in gzip.decompress((raw/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()];assert len(reply)==13 and all(v['errno']==0 for v in reply)
 for i in [1,2,3,4]:
  assert reply[i]['history_depth']==i and {t['function']for t in reply[i]['bindings']}==names and all(t['version']==i for t in reply[i]['bindings'])
  assert all(t['applied']and t['stage']=='current_image_verified'for t in reply[i]['functions'])
  add(kind='batch publication',run=label,version=i,metric='members',value=3,detail='getgroups variant plus unchanged shared-umask/private-personality exports; actual image type join and verifier admission before publication')
 assert reply[5]['differential']['equal']and reply[5]['children_drained']and reply[5]['wait_status']==0
 assert reply[5]['inherited_views']==[dict(history=i,bindings=reply[i]['bindings'])for i in [1,2,3,4]]
 assert reply[6]['bindings']==reply[3]['bindings']and reply[7]['bindings']==reply[2]['bindings']and reply[8]['bindings']==reply[1]['bindings']and reply[9]['bindings']==[]and reply[10]['history_depth']==0
 final=reply[12]['programs'];assert len(final)==12 and all(not v['resident']and v['lookup_errno']==-2 for v in final)
 assert len({v['program_id']for v in final})==12 and len(reply[11]['retired'])==12
 blocks,iterations=(4,100000)if label=='receipt'else(32,200000)
 identities={};queries={};measurements={}
 for arm in ['native','compiled']:
  identity=gzip.decompress((raw/arm/'version.gz').read_bytes()).decode().strip();assert '#6 SMP PREEMPT'in identity;add(kind='executed kernel',run=label,arm=arm,metric='version',value=identity)
  summary=table(raw/arm/'groups.csv.gz');assert len(summary)==2
  for group,v in enumerate(summary):assert v==dict(group=str(group),blocks=str(blocks),policies='5',iterations=str(iterations),checks=str(3400+295*blocks//2),shared_fs='1',shared_groups='1',private_groups='1',errors='0')
  qrows=table(raw/arm/'group-queries.csv.gz');assert len(qrows)==8;queries[arm]=qrows;identities[arm]={int(v['group']):v['pid']for v in qrows}
  assert len(set(identities[arm].values()))==2
  for q in qrows:
   g,version=int(q['group']),int(q['version']);expected=75+(2 if version==g+1 else 0)+(blocks+(blocks//2 if version in [1,2]else 0))*(iterations+2004);assert int(q['queries'])==expected;all_queries+=expected
   add(kind='caller query count',run=label,arm=arm,group=g,version=version+1,metric='calls',value=expected,detail='75 untimed semantic queries per version plus two on the inherited shared group list for each selected distinct version; 2000 warmup and four state/fault calls per cell; lists change size and ID contents every block; repeated selection and file/state controls outside the timed loop')
  ms=table(raw/arm/'group-measurements.csv.gz');assert len(ms)==blocks*10;d={};measurements[arm]=d
  for v in ms:
   h={k:int(x)for k,x in v.items()};g,b,policy=h['group'],h['block'],h['policy'];assert 0<=g<2 and 0<=b<blocks and 0<=policy<5
   assert str(h['pid'])==identities[arm][g]and h['pgrp']==h['pid']and h['cpu']==g and h['version']==(1+((g+b)&1)if policy==4 else policy)
   assert h['iterations']==iterations and h['group_count']==3+((g+b)&1)and h['credential_epoch']==b and h['return_sum']==h['group_count']*iterations and h['begin_ns']<h['end_ns'];assert(g,b,policy)not in d;d[g,b,policy]=h
   add(kind='query-loop sample',run=label,arm=arm,group=g,policy=policy,version=h['version']+1,metric='elapsed_ns',value=h['end_ns']-h['begin_ns'],detail='block='+str(b)+'; '+str(iterations)+' getgroups calls; selection, warmup, state/file checks and observers excluded from priced loops')
  for g in [0,1]:
   ordered=sorted((v for k,v in d.items()if k[0]==g),key=lambda v:v['begin_ns']);assert [(v['block'],v['policy'])for v in ordered]==[(b,((4-o if b&4 else o)+b)%5)for b in range(blocks)for o in range(5)]
  for b in range(blocks):
   for policy in range(5):
    one,two=d[0,b,policy],d[1,b,policy];assert max(one['begin_ns'],two['begin_ns'])<min(one['end_ns'],two['end_ns'])
    initial=(b*15+policy*3)&511;zero=one['mask_previous']==initial and two['mask_previous']==((initial+1)&511);first=two['mask_previous']==initial and one['mask_previous']==((initial+2)&511)
    assert zero!=first and one['mask_final']==two['mask_final']==((initial+(2 if zero else 1))&511);histories+=1
    for metric,num in [('aggregate_loop_ns',(one['end_ns']-one['begin_ns'])+(two['end_ns']-two['begin_ns'])),('pair_completion_ns',max(one['end_ns'],two['end_ns'])-min(one['begin_ns'],two['begin_ns']))]:
     timing[label,arm,metric,b,policy]=num;add(kind='paired timing sample',run=label,arm=arm,policy=policy,metric=metric,value=num,detail='block='+str(b)+'; aggregate is summed elapsed time of two co-running query loops; completion spans their earliest start and latest finish')
 if label=='receipt':
  counters=table(raw/'compiled/session-0/call-counts-pid.csv.gz');attachments=table(raw/'compiled/session-0/sample-attachments.csv.gz');assert len(attachments)==12 and all(v['rc']=='0'for v in attachments)and reply[11]['detached_observers']==12
  for q in queries['compiled']:
   g,version=int(q['group']),int(q['version']);selected=[v for v in counters if v['function']=='__x64_sys_getgroups'and v['tgid']==q['pid']and int(v['version'])==version+1];count=sum(int(v['calls'])for v in selected);assert count==int(q['queries']);observed+=count
   add(kind='observed query engagement',run=label,group=g,version=version+1,metric='calls',value=count,detail='exact per-PID and per-version count, including original, both uniform choices and per-group selection')
   cases=blocks+(blocks//2 if version in [1,2]else 0)
   for function,expected in [('__x64_sys_umask',cases*(3 if g==0 else 1)),('__x64_sys_personality',cases+(version==3))]:
    actual=sum(int(v['calls'])for v in counters if v['function']==function and v['tgid']==q['pid']and int(v['version'])==version+1);assert actual==expected,(g,version,function,actual,expected)
    add(kind='observed state engagement',run=label,group=g,version=version+1,metric=function,value=actual,detail='shared mask exchanges/file-mode checks and private personality readbacks run on the same selected view')
 else:
  assert 'environment'not in plan['sessions'][0]and not any(k in plan['files']for k in ['sample.json','observer.o'])and not(raw/'compiled/session-0/sample-attachments.csv.gz').exists()
 for path in (raw/'compiled/session-0').glob('candidate*.exports.csv.gz'):
  log=path.with_name(path.name.replace('.exports.csv.gz','.verifier.gz'));processed=re.findall(r'processed (\d+) insns \(limit 1000000\)',gzip.decompress(log.read_bytes()).decode());assert processed
  add(kind='runtime verifier load',run=label,metric='processed_instructions',value=processed[-1],detail=str(log))
 assert len(list((raw/'compiled/session-0').glob('candidate*.exports.csv.gz')))==12
 for arm in ['native','compiled']:
  if label=='receipt':continue
  for metric in ['aggregate_loop_ns','pair_completion_ns']:
   by={p:[timing[label,arm,metric,b,p]for b in range(blocks)]for p in range(5)};best=min(range(4),key=lambda p:statistics.median(by[p]));gains=[100*(x-y)/x for x,y in zip(by[best],by[4])];low,high=interval(gains)
   add(kind='current per-process benefit',run=label,arm=arm,policy=4,metric=metric+'_gain_percent',value=statistics.median(gains),low=low,high=high,detail='faster uniform policy='+str(best)+' (0 original,1 three-group,2 four-group,3 combined);32 paired blocks; median paired percentages, deterministic 95% bootstrap interval; '+('current-image measured benefit'if low>0 else 'no positive benefit established'))
   for kind,reference,chosen in [('uniform combined benefit',0,3),('earlier choice set comparison',min(range(3),key=lambda p:statistics.median(by[p])),4)]:
    contrast=[100*(x-y)/x for x,y in zip(by[reference],by[chosen])];lo,hi=interval(contrast)
    add(kind=kind,run=label,arm=arm,policy=chosen,metric=metric+'_gain_percent',value=statistics.median(contrast),low=lo,high=hi,detail='reference policy='+str(reference)+'; 32 matched blocks; original=0, three=1, four=2, combined=3, adaptive=4; does not isolate a compiler-pass effect')

   for policy,values in by.items():add(kind='timing median',run=label,arm=arm,policy=policy,metric=metric,value=statistics.median(values),detail='32 blocks; same two process groups and same useful query count for every choice; native uses unchanged Linux for all labels')
   if metric=='aggregate_loop_ns':
    for policy,values in by.items():add(kind='absolute query timing',run=label,arm=arm,policy=policy,metric='ns_per_query',value=statistics.median(values)/(2*iterations),detail='median summed elapsed loop time divided by 400000 queries; includes the syscall and compiled/native body, not an isolated price for process version selection')
if(r/'both/compiled.json.gz').exists():
 stopped=value(r/'both/compiled.json.gz');assert len(stopped)==1 and stopped[0]['stage']=='assembly-requirements'
 add(kind='retained source stop',version='both-initial',metric='compiled',value=0,detail=stopped[0]['diagnostic'].strip())
for label,expected in [('controls-red',-6),('controls',0),('read-controls',2),('read-refusal-controls',0)]:
 path=r/'repair'/(label+'-command.json.gz')
 if not path.exists():
  assert label in ['controls-red','read-controls'];continue
 item=value(path);assert item['rc']==expected
 add(kind='host diagnostic',run=label,metric='rc',value=expected,detail=(item['stdout']+item['stderr']).strip()+('; producer invoked without required IR arguments; no control executed'if label=='read-controls'else''))
assert '56 checked-user-write caller controls passed'in value(r/'repair/controls-command.json.gz')['stdout']
assert len(value(r/'repair/read-refusal-controls-command.json.gz')['stdout'].splitlines())==14
for metric,num in [('KVM_boots',4+2*len(a.runs)),('native_comparisons',len(a.runs)),('fresh_source_versions',4),('new_function_names',0),('runtime_verified_loads',12*len(a.runs)),('tracked_ids_reclaimed',12*len(a.runs)),('shared_exchange_histories_both_guests',histories),('group_queries_both_guests',all_queries),('observed_group_queries',observed),('workload_credential_replacements_both_guests',4*sum(4 if v=='receipt'else 32 for v in a.runs))]:add(kind='summary',metric=metric,value=num,detail='same shared-state layouts; every block replaces private supplementary-group length and IDs before all five choices; ten-length/fault controls, inherited shared groups and shared masks; bounded tests do not prove general compatibility')
with a.out.open('w')as stream:writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert a.out.stat().st_size<1_000_000
print(json.dumps([v for v in rows if v['kind']=='current per-process benefit']))
