#!/usr/bin/env python3
"""Recompute pilot/final decisions, actual SHA execution and charged comparisons."""
import argparse,csv,gzip,hashlib,io,json,math,sys,tarfile
from collections import Counter,defaultdict
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):
 data=gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text()
 return list(csv.DictReader(io.StringIO(data)))
def audit(raw,report_path=None):
 raw=Path(raw).absolute();plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');prep=record(raw/'preparation.json.gz');assert state['complete']and state['KVM_boots']==4
 assert(plan['callers'],plan['guest_cpus'],plan['future_jobs'],plan['pilot_blocks'],plan['blocks'])==(16,8,49152,8,32)
 allowance=record(Path(plan['reference_run'])/'plan.json.gz')['rollout_allowance_ns'];assert plan['rollout_allowance_ns']==allowance
 pattern=bytes((i*29+7)&255 for i in range(256));fixtures={str(size):hashlib.sha256((pattern*((size+255)//256))[:size]).hexdigest()for size in[0,1,55,56,63,64,65,4096,1<<20]};assert record(raw/'fixtures.json.gz')==fixtures
 expected={};numeric=jobs_count=groups_count=requests=zeros=state_pairs=live_owners=0;keeps={m:0 for m in['full','screen']};early=advances=0;guest_times={}
 def expect(key,**values):assert key not in expected;expected[key]=values
 for copy in[1,2]:
  for mode in['full','screen']:
   guest=raw/f'copy-{copy}-{mode}';assert gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()==b'0'and table(guest/'complete.csv.gz')==[dict(complete='1',errors='0')]
   outcome={k:int(v)for k,v in table(guest/'outcome.csv.gz')[0].items()};dc={k:int(v)for k,v in table(guest/'decision-cost.csv.gz')[0].items()};assert outcome['screen_enabled']==int(mode=='screen')and outcome['keep']in[0,1]and dc['prefix_ns']==prep['shared_ns']+(prep['screen_extra_ns']if mode=='screen'else 0)and dc['boot_before_main_excluded']==1
   batches=table(guest/'batches.csv.gz');calibration=defaultdict(dict)
   for row in batches:
    if row['stage']=='calibration':
     block,arm,ordinal=int(row['block']),int(row['owner_arm']),int(row['ordinal']);order=[[0,1,2],[1,2,0],[2,0,1],[0,2,1],[2,1,0],[1,0,2]][block%6]
     if copy==2:order=list(reversed(order))
     assert order[ordinal]==arm and block not in calibration[arm];calibration[arm][block]=int(row['batch_ns'])//16
   if mode=='screen':
    pilot={k:int(v)for k,v in table(guest/'screen.csv.gz')[0].items()};med=[sorted(calibration[a][b]for b in range(8))[4]for a in range(3)];wins=[sum(calibration[2][b]*100<=calibration[a][b]*95 for b in range(8))for a in[0,1]]
    performance=int(med[2]*100<=med[0]*95 and med[2]*100<=med[1]*95 and min(wins)>=6);credit=max(min(med[:2])-med[2],0)*49152;fee=pilot['prefix_ns']+pilot['selection_ns']+3*pilot['sampled_ns']+allowance
    assert dc['prefix_ns']<=pilot['prefix_ns']<=dc['prefix_ns']+dc['qualification_ns']and outcome['screen_wall_ns']>=pilot['selection_ns']
    assert pilot['sampled_ns']>=sum(int(x['batch_ns'])for x in batches if x['stage']=='calibration'and int(x['block'])<8)
    truth=dict(advance=int(performance and credit>=fee),performance=performance,original_wins=wins[0],unchanged_wins=wins[1],original_ns=med[0],unchanged_ns=med[1],proposal_ns=med[2],credit_ns=credit,predicted_fee_ns=fee,prefix_ns=pilot['prefix_ns'],sampled_ns=pilot['sampled_ns'],remaining_estimate_ns=3*pilot['sampled_ns'],rollout_allowance_ns=allowance,future_jobs=49152,selection_ns=pilot['selection_ns']);assert pilot==truth;expect(('pilot',copy,mode),**truth)
    rejected=1-truth['advance'];early+=rejected;advances+=truth['advance']
   else:
    rejected=0;assert not(guest/'screen.csv.gz').exists()and outcome['screen_wall_ns']==0
   blocks=8 if rejected else 32;assert outcome['screened_out']==rejected and outcome['sampled_blocks']==blocks and outcome['full_decision_available']==1-rejected
   assert all(set(calibration[a])==set(range(blocks))for a in range(3))
   if not rejected:
    d={k:int(v)for k,v in table(guest/'decision.csv.gz')[0].items()};med=[sorted(calibration[a].values())[16]for a in range(3)];wins=[sum(calibration[2][b]*100<=calibration[a][b]*95 for b in range(32))for a in[0,1]];performance=int(med[2]*100<=med[0]*95 and med[2]*100<=med[1]*95 and min(wins)>=24);credit=max(min(med[:2])-med[2],0)*49152;qualification=dc['prefix_ns']+dc['qualification_ns']+d['selection_ns'];fee=qualification+allowance;keep=int(performance and credit>=fee)
    truth=dict(keep_local=keep,keep_history=keep,performance=performance,original_wins=wins[0],unchanged_wins=wins[1],original_ns=med[0],unchanged_ns=med[1],proposal_ns=med[2],local_fee_ns=fee,history_fee_ns=fee,credit_ns=credit,future_jobs=49152,selection_ns=d['selection_ns'],qualification_fee_ns=qualification,rollout_allowance_ns=allowance);assert d==truth and dc['decision_finalize_wall_ns']>=d['selection_ns'];expect(('decision',copy,mode),**truth)
   else:
    keep=0;assert not(guest/'decision.csv.gz').exists()
   assert outcome['keep']==keep;keeps[mode]+=keep;expect(('outcome',copy,mode),**outcome);expect(('qualification',copy,mode),**dc)
   owner_rows=table(guest/'owners.csv.gz');owners={(int(x['owner_arm']),int(x['worker'])):int(x['map_id'])for x in owner_rows};assert len(owners)==len(set(owners.values()))==48
   for row in owner_rows:assert int(row['cpu'])==int(row['worker'])%8
   groups=defaultdict(list);commands=defaultdict(int);jobs=table(guest/'jobs.csv.gz');assert len(jobs)==49152+768+blocks*48
   for row in jobs:
    size,arm,worker=int(row['size']),int(row['owner_arm']),int(row['worker']);stage=row['stage'];version=1 if stage=='before'else(3 if keep else 1)if stage=='production'else arm+1;chunk=128 if version==3 else 16;calls=(size//64+chunk-1)//chunk+3
    assert row['digest']==fixtures[str(size)]and int(row['compiled'])==1 and int(row['version'])==version and int(row['input_bytes'])==size and int(row['initializations'])==2 and int(row['source_blocks'])==size//64+1+int(size%64>=56)and int(row['commands'])==calls and int(row['failures'])==0
    if stage=='production':assert arm==0 and size==1<<20 and 0<=int(row['block'])<3072
    groups[tuple(row[k]for k in['stage','size','owner_arm','block','ordinal'])].append(row);commands[stage,arm,worker]+=calls;requests+=calls;jobs_count+=1;zeros+=int(row['task_clock_ns'])==0
   assert len(batches)==3072+48+blocks*3 and len(groups)==len(batches)
   for row in batches:
    parts=groups[tuple(row[k]for k in['stage','size','owner_arm','block','ordinal'])];assert len(parts)==int(row['jobs'])==16 and{int(x['worker'])for x in parts}==set(range(16))and sum(int(x['task_clock_ns'])for x in parts)==int(row['task_clock_ns'])and int(row['job_ns'])==int(row['batch_ns'])//16;groups_count+=1
   production=[x for x in batches if x['stage']=='production'];assert len(production)==3072 and{int(x['block'])for x in production}==set(range(3072));wall=sum(int(x['batch_ns'])for x in production);cpu=sum(int(x['task_clock_ns'])for x in production)
   expect(('production',copy,mode),jobs=49152,batches=3072,wall_ns=wall,task_clock_ns=cpu,wall_ns_per_job=F(wall,49152),CPU_ns_per_job=F(cpu,49152),requests=sum(commands['production',0,w]for w in range(16)),version=3 if keep else 1)
   starts={int(x['worker']):x for x in table(guest/'production-start.csv.gz')};ends={int(x['worker']):x for x in table(guest/'production-end.csv.gz')};assert set(starts)==set(ends)==set(range(16))
   for worker in range(16):
    a,b=starts[worker],ends[worker];before=sum(v for(stage,arm,w),v in commands.items()if stage!='production'and arm==0 and w==worker);assert int(a['map_id'])==int(b['map_id'])==owners[0,worker]and int(a['calls'])==before and int(b['calls'])==before+commands['production',0,worker]and int(a['version'])==int(b['version'])==(3 if keep else 1)
   live=table(guest/'live-publication.csv.gz');assert len(live)==16
   for row in live:
    worker=int(row['worker']);assert int(row['keep'])==keep and int(row['map_before'])==int(row['map_after'])==owners[0,worker]and int(row['calls_before'])==int(row['calls_after'])==int(starts[worker]['calls'])>0 and row['state_equal']=='1';expect(('live_owner',copy,mode,worker),**{k:int(v)for k,v in row.items()});live_owners+=1
   pairs=list(guest.glob('state-*-before.bin.gz'));assert len(pairs)==32+16*keep
   for before in pairs:
    after=Path(str(before).replace('-before.bin.gz','-after.bin.gz'));data=gzip.decompress(before.read_bytes());assert data and data==gzip.decompress(after.read_bytes());state_pairs+=1
   transitions=table(guest/'transitions.csv.gz');assert len(transitions)==len(pairs)*5 and Counter(int(x['operation'])for x in transitions)==Counter({op:len(pairs)for op in range(5)})
   for row in transitions:assert int(row['result'])>=0 and(int(row['operation'])<3 or int(row['result'])==0)
   elapsed=record(raw/f'copy-{copy}-{mode}-elapsed.json.gz')['ns'];guest_times[copy,mode]=elapsed;expect(('execution',copy,mode),guest_ns=elapsed)
  c=record(raw/f'costs-{copy}.json.gz');assert c['full_total_ns']==prep['shared_ns']+guest_times[copy,'full']and c['screen_total_ns']==prep['shared_ns']+prep['screen_extra_ns']+guest_times[copy,'screen']
 charged=(raw/'supervisor-exit.json.gz').exists();clock=record(raw/'supervisor-exit.json.gz')['elapsed_ns']if charged else record(raw/'clock.json.gz')['ns'];remainder=clock-prep['shared_ns']-prep['screen_extra_ns']-sum(guest_times.values());assert remainder>=0
 for copy in[1,2]:
  full=prep['shared_ns']+guest_times[copy,'full'];screen=prep['shared_ns']+prep['screen_extra_ns']+guest_times[copy,'screen']+remainder
  expect(('mode_cost',copy),full_ns=full,screen_ns=screen,full_minus_screen_ns=full-screen,screen_over_full=F(screen,full),screen_extra_preparation_ns=prep['screen_extra_ns'],remainder_charged_ns=remainder)
 reference=prep['shared_ns']+guest_times[1,'full']+guest_times[2,'full']
 for k,v in dict(completed_evaluation_ns=clock,two_full_agent_futures_reference_ns=reference,reference_minus_evaluation_ns=reference-clock).items():expect(('trial_accounting',k),value=v)
 counts=dict(postprocessing_charged=int(charged),actual_KVM_boots=4,checked_digests=jobs_count,provider_receipts=jobs_count,private_owners=192,screen_rejections=early,screen_advances=advances,full_keeps=keeps['full'],screen_keeps=keeps['screen'],agent_policy_outcomes=4,pilot_decisions=2,original_selector_invocations=2+advances,published_exercised_owners=16*sum(keeps.values()),proposal_production_jobs=49152*sum(keeps.values()),production_jobs=196608,compiled_provider_requests=requests,child_counter_sum_groups=groups_count,zero_child_task_clocks=zeros,global_remainder_ns=remainder,new_candidates=0,new_selector_policies=1,inferred_avoided_loss_credit_ns=0)
 for k,v in counts.items():expect(('count',k),value=v)
 for k,v in prep.items():expect(('preparation',k),value=v)
 seen=set()
 for row in table(Path(report_path)if report_path else raw/'report.csv.gz'):
  kind=row['kind'];key=(kind,row['metric'])if kind in['count','preparation','trial_accounting']else(kind,int(row['copy']))if kind=='mode_cost'else(kind,int(row['copy']),row['mode'],int(row['worker']))if kind=='live_owner'else(kind,int(row['copy']),row['mode']);assert key in expected and key not in seen;seen.add(key)
  for field,value in expected[key].items():assert math.isclose(float(row[field]),float(value),rel_tol=1e-12,abs_tol=1e-9),(key,field,row[field],value);numeric+=1
 assert seen==set(expected)
 source=Path(plan['source_run']);inputs=retained_work_members(source,{'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so'})
 for name,value in inputs.items():assert(raw/'work'/name).read_bytes()==value
 assert gzip.decompress((raw/'select.cpp.gz').read_bytes())==gzip.decompress((Path(plan['reference_run'])/'select.cpp.gz').read_bytes())
 archives=0
 with tarfile.open(raw/'work.tar.gz','r:gz')as archive:
  for member in archive:
   if member.isfile():assert archive.extractfile(member).read()==(raw/member.name).read_bytes();archives+=1
 apps=record(raw/'application-inputs.json.gz');origin=Path(apps['source'])
 for c in[1,2]:
  for m in['full','screen']:
   for name in apps['names']:assert(raw/f'work/copy-{c}-{m}-guest/fs'/name).read_bytes()==(origin/name).read_bytes()
 proof=dict(**counts,independent_numeric_fields=numeric,input_artifacts_equal=7,application_files_equal=12,original_selector_source_equal=True,closed_archive_files_equal=archives,owner_state_pairs=state_pairs,live_owner_rows=live_owners)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));print(json.dumps(proof),flush=True);return proof
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw,a.report)
