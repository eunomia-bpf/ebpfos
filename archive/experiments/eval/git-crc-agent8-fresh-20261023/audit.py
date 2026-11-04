#!/usr/bin/env python3
"""Reconcile execution, the 8-block selection rule and measured cost identity."""
import argparse,collections,csv,gzip,hashlib,io,json,math,random,statistics,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def audit(raw,report=None):
 plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');assert state['complete']and state['KVM_boots']==(3 if plan.get('resume_run')else 2) and plan['future_jobs']==16384 and plan['callers']==plan['batch_jobs']==32 and plan['mode_order']==['control','agent']and plan['copy']==2;sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
 prior_setup=Path(plan['prior_setup_run'])if plan.get('prior_setup_run')else None
 if prior_setup:
  assert record(prior_setup/'state.json.gz')['KVM_boots']==0 and record(prior_setup/'supervisor-exit.json.gz')['returncode']==1 and record(raw/'prior-failed-study.json.gz')['ns']==record(prior_setup/'supervisor-exit.json.gz')['elapsed_ns']
 previous_pair=Path(plan['previous_pair'])
 source=Path(plan['source_run']);component=retained_work_members(source,{'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'})
 for n,v in component.items():assert(raw/'work'/n).read_bytes()==v
 assert retained_work_members(previous_pair,set(component))==component
 for n in ['control.cpp','select.cpp']:assert gzip.decompress((raw/(n+'.gz')).read_bytes())==gzip.decompress((previous_pair/(n+'.gz')).read_bytes())
 applications=['git','ld.so','libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']
 control_root=Path(plan['resume_run'])if plan.get('resume_run')else raw
 for n in applications:assert(control_root/'work/copy-1-control-guest/fs'/n).read_bytes()==(raw/'work/copy-1-agent-guest/fs'/n).read_bytes()
 for n in applications:assert(raw/'work/copy-1-agent-guest/fs'/n).read_bytes()==(previous_pair/'work/copy-1-control-guest/fs'/n).read_bytes()
 prior=Path(plan['heldout_run']);fixtures=retained_work_members(prior,{l+s for l in ['calibration','heldout']for s in ['.pack','.expected.idx','.expected.hash']})
 for n,v in fixtures.items():
  if n.startswith('calibration'):assert(raw/'work'/n).read_bytes()==v
 meta=record(raw/'fixtures.json.gz');fresh=meta['heldout'];disjoint=record(raw/'fixture-disjointness.json.gz');assert plan['heldout_seed']==fresh['seed']==0x574B465245534831 and fresh['source_bytes']==16777216 and fresh['distinct_objects']==fresh['requested_objects']==32
 rng=random.Random(plan['heldout_seed']);expected_ids=[]
 for i in range(32):
  data=rng.randbytes(524288);expected_ids.append(hashlib.sha1(b'blob 524288\0'+data).hexdigest())
 def index_ids(data):
  assert data[:4]==b'\xfftOc'and int.from_bytes(data[4:8],'big')==2;count=int.from_bytes(data[8+255*4:8+256*4],'big');assert count==32;return sorted(data[1032+i*20:1032+(i+1)*20].hex()for i in range(count))
 current=(raw/'work/heldout.expected.idx').read_bytes();fresh_ids=index_ids(current);assert fresh_ids==sorted(expected_ids)==disjoint['heldout_object_ids'];assert disjoint['calibration_object_ids']==index_ids(fixtures['calibration.expected.idx'])and disjoint['previous_production_object_ids']==index_ids(fixtures['heldout.expected.idx']);assert not set(fresh_ids)&(set(disjoint['calibration_object_ids'])|set(disjoint['previous_production_object_ids']))and disjoint['calibration_intersection_count']==disjoint['previous_production_intersection_count']==0 and disjoint['seed_selected_before_measurement']
 assert fresh['index_bytes']==len(current)and fresh['pack_bytes']==(raw/'work/heldout.pack').stat().st_size and fresh['expected_hash']==(raw/'work/heldout.expected.hash').read_text()
 for mode in ['control','agent']:
  g=raw/('copy-1-'+mode);assert gzip.decompress((g/'native-oracle.rc.gz').read_bytes()).strip()==b'0'and gzip.decompress((g/'native-oracle.hash.gz').read_bytes()).strip().decode()==fresh['expected_hash']and gzip.decompress((g/'native-oracle.idx.gz').read_bytes())==current
 selector=gzip.decompress((raw/'select.cpp.gz').read_bytes());previous=gzip.decompress((Path(plan['prior_priced_run'])/'select.cpp.gz').read_bytes());assert selector.replace(b'size()!=8',b'size()!=32').replace(b'i<8',b'i<32').replace(b'wins>=6&&controls>=6',b'wins>=24&&controls>=24')==previous
 assert plan['blocks']==8
 assert gzip.decompress((raw/'control.cpp.gz').read_bytes()).replace(b'block<8',b'block<16')==gzip.decompress((raw/'previous-policy-control.cpp.gz').read_bytes())
 assert selector.replace(b'size()!=8',b'size()!=16').replace(b'i<8',b'i<16').replace(b'wins>=6&&controls>=6',b'wins>=12&&controls>=12')==gzip.decompress((raw/'previous-policy-select.cpp.gz').read_bytes())
 limits=table(raw/'copy-1-agent/fd-limit.csv.gz');assert len(limits)==1 and int(limits[0]['actual_soft'])>=4096 and limits[0]['actual_hard']==limits[0]['inherited_hard']
 failed_boundaries=0
 if plan.get('resume_run'):
  failed=Path(plan['resume_run']);assert b'Too many open files'in gzip.decompress((failed/'copy-1-agent/stderr.gz').read_bytes())and record(failed/'supervisor-exit.json.gz')['returncode']==1
  for f in(failed/'copy-1-agent').glob('checks-*.csv.gz'):
   observed=table(f);assert all(x['expected']==x['result']for x in observed);failed_boundaries+=len(observed)
 d=table(raw/'copy-1-agent/decision.csv.gz')[0];keep=int(d['keep_reuse']);assert keep in [0,1];totals={};jobs_read=checks=owners=compiled_requests=provider_calls=published=state_pairs=0;production={}
 for mode in ['control','agent']:
  g=raw/('copy-1-'+mode);limit=table(g/'fd-limit.csv.gz');assert len(limit)==1 and limit[0]['actual_soft']==limit[0]['actual_hard']=='4096'and limit[0]['actual_hard']==limit[0]['inherited_hard']
  assert gzip.decompress((g/'control.rc.gz').read_bytes()).strip()==b'0'and table(g/'complete.csv.gz')==[dict(complete='1',errors='0')]and table(g/'clock.csv.gz')==[dict(start='hpet',end='hpet')]and table(g/'capacity.csv.gz')==[dict(online_cpus='8',callers='32')]
  o=table(g/'owners.csv.gz');expected_phases=['base']if mode=='control'else['base','unchanged','proposal'];assert len(o)==32*len(expected_phases)and len({x['map_id']for x in o})==len(o)and {(int(x['worker']),x['phase'],int(x['cpu']))for x in o}=={(w,p,w%8)for w in range(32)for p in expected_phases};owners+=len(o)
  for x in o:
   worker,phase=int(x['worker']),x['phase'];c=table(g/f'checks-{phase}-{worker}.csv.gz');expected_count=40 if mode=='control'or phase=='base'and not keep else 80;assert len(c)==expected_count and all(y['expected']==y['result']and int(y['version'])==({'base':1,'unchanged':2,'proposal':3}[y['phase']])for y in c);checks+=len(c)
   t=table(g/f'transitions-{phase}-{worker}.csv.gz');replaced=mode=='agent'and(phase!='base'or keep);assert[(y['phase'],int(y['operation']))for y in t]==([(phase if phase!='base'else'proposal',i)for i in [0,1,2]]+[('restore',i)for i in [3,4]]if replaced else[])
   for name in {y['phase']for y in t}:
    q=[y for y in t if y['phase']==name];assert len({(y['crc'],y['calls'])for y in q})==1 and all(int(y['result'])>=0 and(name!='restore'or int(y['result'])==0)for y in q);state_pairs+=1
  jobs=table(g/'jobs.csv.gz');b=table(g/'batches.csv.gz');assert len(jobs)==(16384 if mode=='control'else 17152)and len(b)==(512 if mode=='control'else 536);group=collections.defaultdict(list)
  for x in jobs:
   role,phase=x['role'],x['phase'];pack='calibration'if role in ['calibration','oracle']else'heldout';info=meta[pack];assert x['pack']==pack and x['hash']==info['expected_hash']and x['index_match']=='1'and int(x['index_bytes'])==info['index_bytes'];assert int(x['compiled'])==int(role!='oracle');assert int(x['version'])==({'base':1,'unchanged':2,'proposal':3,'builtin':1}[phase]);assert phase==('proposal'if mode=='agent'and keep else'base')if role=='selected'else True
   if phase!='builtin':assert all(int(x[k])>0 for k in ['calls','bytes','commands']);compiled_requests+=int(x['commands'])*int(x['compiled']);provider_calls+=int(x['calls'])
   else:assert x['calls']==x['bytes']==x['commands']=='0'
   group[role,phase,int(x['block'])].append(x)
  expected=[]
  if mode=='agent':
   orders=[['base','unchanged','proposal'],['base','proposal','unchanged'],['unchanged','base','proposal'],['unchanged','proposal','base'],['proposal','base','unchanged'],['proposal','unchanged','base']]
   for block in range(8):
    expected.extend(('calibration',p,block)for p in reversed(orders[block%6]))
  expected.extend(('selected','proposal'if mode=='agent'and keep else'base',b)for b in range(512));assert [(x['role'],x['phase'],int(x['block']))for x in b]==expected and len(group)==len(b)
  for x in b:
   part=group[x['role'],x['phase'],int(x['block'])];assert len(part)==32 and {int(y['worker'])for y in part}==set(range(32))and x['jobs']=='32'and int(x['batch_ns'])//32==int(x['job_ns'])and int(x['batch_ns'])>0
  jobs_read+=len(jobs);production[mode]=[int(x['batch_ns'])for x in b if x['role']=='selected'];totals[mode]=record(raw/('copy-1-'+mode+'-elapsed.json.gz'))['ns']
  if mode=='agent':
   live=table(g/'live-publication.csv.gz');end=table(g/'live-end.csv.gz');assert len(live)==len(end)==32 and {int(x['worker'])for x in live}==set(range(32))
   for x in live:
    assert x['keep']==str(keep)and x['map_id_before']==x['map_id_after']and x['crc_before']==x['crc_after']and x['calls_before']==x['calls_after']and int(x['calls_before'])>40
    y=next(y for y in end if y['worker']==x['worker']);assert y['map_id']==x['map_id_before']and int(y['calls'])>int(x['calls_after']);published+=keep
 b=table(raw/'copy-1-agent/batches.csv.gz');values={p:[int(x['job_ns'])for x in b if x['role']=='calibration'and x['phase']==p]for p in ['base','unchanged','proposal']};median={p:sorted(v)[4]for p,v in values.items()};a,u,c=[median[p]for p in ['base','unchanged','proposal']];wins=sum(x*100<=y*95 for x,y in zip(values['proposal'],values['base']));controlwins=sum(x*100<=y*95 for x,y in zip(values['proposal'],values['unchanged']));performance=int(c*100<=a*95 and c*100<=u*95 and wins>=6 and controlwins>=6);priorrows=table(raw/'prior-rollout-report.csv.gz');episodes=[x for x in priorrows if x['kind']=='qualification_decision'and int(x['future_selected_jobs'])>0];allowance=max(int(x['future_overhead_ns'])for x in episodes);p=record(raw/'preparation.json.gz');dc=table(raw/'copy-1-agent/decision-cost.csv.gz')[0];assert int(dc['prefix_cost_ns'])==p['shared_ns']+p['agent_extra_ns'];qualification=p['shared_ns']+p['agent_extra_ns']+int(dc['local_qualification_ns'])+int(d['selection_ns']);fee=qualification+allowance;credit=max(0,min(a,u)-c)*16384;history=record(raw/'historical-charge.json.gz')['ns']
 expected=dict(keep_reuse=int(performance and credit>=fee),keep_history=int(performance and credit>=fee+history),performance=performance,original_wins=wins,unchanged_wins=controlwins,original_ns=a,unchanged_ns=u,proposal_ns=c,reuse_fee_used_ns=fee,history_fee_used_ns=fee+history,credit_ns=credit,future_jobs=16384,qualification_fee_used_ns=qualification,rollout_allowance_ns=allowance,keep_without_rollout_allowance=int(performance and credit>=qualification),prior_rollout_episodes=len(episodes))
 for k,v in expected.items():assert int(d[k])==v,(k,d[k],v)
 members=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as archive:
  for m in archive:
   if m.isfile():assert archive.extractfile(m).read()==(raw/m.name).read_bytes();members+=1
 proof=dict(controller_and_selector_equal_previous_policy=True,executed_qualification_blocks=8,executed_required_wins=6,controller_unchanged=True,fresh_native_oracle_outputs=2,production_objects_disjoint_calibration=True,production_objects_disjoint_previous=True,fresh_production_seed=plan['heldout_seed'],fresh_production_hash=fresh['expected_hash'],actual_KVM_attempts=3 if plan.get('resume_run')else 2,failed_setup_attempts=1 if plan.get('resume_run')else 0,failed_setup_observed_boundaries=failed_boundaries,completed_guests=2,agent_decisions=1,checked_Git_outputs=jobs_read,CRC_boundaries=checks,private_owners=owners,compiled_provider_requests=compiled_requests,public_crc_calls=provider_calls,retained_proposals=keep,production_published_owners=published,proposal_production_jobs=16384*keep,live_owner_rows=32,state_preserving_operation_groups=state_pairs,input_artifacts_byte_equal=7,application_files_byte_equal=11,calibration_fixture_files_byte_equal=3,fresh_production_fixture_files=3,selector_unchanged=True,decision_fields_checked=len(expected),closed_archive_files_equal=members,closed_archives=1+int(prior_setup is not None),prior_host_setup_failures=int(prior_setup is not None),new_candidates=0,new_controlled_names=0,inferred_avoided_loss_credit_ns=0)
 assert jobs_read==33536 and checks==7680+1280*keep and owners==128 and published==32*keep
 report_path=Path(report)if report else raw/'report.csv.gz'
 if report_path.exists():
  rows=table(report_path);published_counts={x['metric']:x['value']for x in rows if x['kind']=='count'};assert published_counts=={k:str(v)for k,v in proof.items()};row=next(x for x in rows if x['kind']=='decision');assert {k:row[k]for k in d}==d;prices=[x for x in rows if x['kind']=='production'];assert len(prices)==2
  for x in prices:
   mode=x['mode'];v=production[mode];fields=dict(version=3 if mode=='agent'and keep else 1,jobs=16384,batches=512,total_ns=sum(v),mean_ns_per_job=sum(v)/16384,median_batch_ns=statistics.median(v),p05_batch_ns=sorted(v)[25],p95_batch_ns=sorted(v)[486])
   for k,value in fields.items():assert math.isclose(float(x[k]),value,rel_tol=2e-12,abs_tol=1e-7)
  qrows=[x for x in rows if x['kind']=='qualification'];assert len(qrows)==3 and {x['phase']for x in qrows}==set(values)
  for x in qrows:
   v=values[x['phase']];assert int(x['blocks'])==8 and int(x['upper_median_job_ns'])==sorted(v)[4]and int(x['minimum_job_ns'])==min(v)and int(x['maximum_job_ns'])==max(v)
  grows=[x for x in rows if x['kind']=='guest'];assert len(grows)==2 and {x['mode']:int(x['total_ns'])for x in grows}==totals
  if(raw/'initial-readback-clock.json.gz').exists():
   prior=record(raw/'prior-failed-study.json.gz')['ns']if(raw/'prior-failed-study.json.gz').exists()else 0;closed=prior+record(raw/'supervisor-exit.json.gz')['elapsed_ns']+record(raw/'initial-readback-clock.json.gz')['ns'];remainder=closed-sum(totals.values())-p['shared_ns']-p['agent_extra_ns'];cost=dict(prior_failed_study_ns=prior,shared_preparation_ns=p['shared_ns'],agent_extra_preparation_ns=p['agent_extra_ns'],control_guest_ns=totals['control'],agent_guest_ns=totals['agent'],closed_study_ns=closed,failed_setup_and_observer_remainder_ns=remainder,standalone_control_ns=p['shared_ns']+totals['control'],standalone_agent_ns=p['shared_ns']+p['agent_extra_ns']+totals['agent']+remainder,standalone_control_minus_agent_ns=totals['control']-p['agent_extra_ns']-totals['agent']-remainder,study_one_future_reference_ns=p['shared_ns']+totals['control'],study_one_future_balance_ns=p['shared_ns']+totals['control']-closed,production_control_minus_agent_ns=sum(production['control'])-sum(production['agent']),new_savings_credit_ns=0);assert {x['metric']:int(x['value'])for x in rows if x['kind']=='cost'}==cost
 if report_path.exists():
  fixture_rows=[x for x in rows if x['kind']=='production_fixture'];assert len(fixture_rows)==1;row=fixture_rows[0]
  for key,value in dict(seed=fresh['seed'],expected_hash=fresh['expected_hash'],objects=32,source_bytes=16777216,calibration_intersection=0,previous_production_intersection=0).items():assert row[key]==str(value)
  assert {x['kind']for x in rows}<=set(['decision','production','guest','qualification','cost','production_fixture','count'])
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-independent-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
