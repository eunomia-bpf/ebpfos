#!/usr/bin/env python3
"""Independently read actual SHA jobs, selection, owner state and cost arithmetic."""
import argparse,csv,gzip,hashlib,io,json,math,tarfile
from collections import Counter,defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def audit(run,report_path=None):
 run=Path(run).absolute();state=record(run/'state.json.gz');assert state['complete']and state['KVM_boots']==6;plan=record(run/'plan.json.gz');prep=record(run/'preparation.json.gz');assert plan['input_bytes']==1<<20 and plan['future_jobs']==49152 and plan['blocks']==32 and plan['callers']==16 and plan['guest_cpus']==8 and plan['batch_jobs']==16 and plan['concurrent_guests']==1
 previous=Path(plan['control_run']);subtotals=[]
 for copy in [1,2]:
  p=previous/f'scale-{copy}';subtotals.append(sum(int(r['elapsed_ns'])for r in table(p/'transitions.csv.gz')if r['arm']=='proposal'and int(r['operation'])in[0,1,2])+sum(int(r['batch_ns'])for r in table(p/'batches.csv.gz')if r['stage']=='boundary'and r['arm']=='proposal'))
 history=record(Path(plan['baseline_run'])/'plan.json.gz')['partial_history_ns']+record(Path(plan['baseline_run'])/'supervisor-exit.json.gz')['elapsed_ns'];assert plan['partial_history_ns']==history and plan['prior_publication_subtotals_ns']==subtotals and plan['rollout_allowance_ns']==max(subtotals)
 pattern=bytes((i*29+7)&255 for i in range(256));fixtures={}
 for size in [0,1,55,56,63,64,65,4096,1<<20]:
  digest=hashlib.sha256();left=size
  while left:data=(pattern*4096)[:min(left,1<<20)];digest.update(data);left-=len(data)
  fixtures[str(size)]=digest.hexdigest()
 assert fixtures==record(run/'fixtures.json.gz');rows=table(Path(report_path)if report_path else run/'report.csv.gz');expected={};jobs_total=0;groups_total=0;owner_count=0;requests=0;zeros=0;kept=0;state_pairs=0;numeric=0;live_count=0;all_elapsed=0;prices={};costs_by_copy={};guest_ns={}
 def expect(key,**values):assert key not in expected;expected[key]=values
 for copy in [1,2]:
  agent=run/f'copy-{copy}-agent';d={k:int(v)for k,v in table(agent/'decision.csv.gz')[0].items()};dc={k:int(v)for k,v in table(agent/'decision-cost.csv.gz')[0].items()};assert dc['prefix_ns']==prep['shared_ns']+prep['agent_extra_ns']and dc['boot_before_main_excluded']==1 and dc['selector_wall_ns']>=d['selection_ns'];kept+=d['keep_local'];assert d['keep_local']in[0,1]
  calibration=defaultdict(dict)
  for row in table(agent/'batches.csv.gz'):
   if row['stage']=='calibration':
    block,arm,ordinal=int(row['block']),int(row['owner_arm']),int(row['ordinal']);order=[[0,1,2],[1,2,0],[2,0,1],[0,2,1],[2,1,0],[1,0,2]][block%6]
    if copy==2:order=list(reversed(order))
    assert order[ordinal]==arm and block not in calibration[arm];calibration[arm][block]=int(row['batch_ns'])//16
  assert all(set(calibration[a])==set(range(32))for a in range(3));med=[sorted(calibration[a].values())[16]for a in range(3)];wins=[sum(calibration[2][b]*100<=calibration[a][b]*95 for b in range(32))for a in [0,1]];performance=int(med[2]*100<=med[0]*95 and med[2]*100<=med[1]*95 and min(wins)>=24);credit=max(min(med[:2])-med[2],0)*49152;qualification=dc['prefix_ns']+dc['qualification_ns']+d['selection_ns'];fee=qualification+max(subtotals)
  decision=dict(keep_local=int(performance and credit>=fee),keep_history=int(performance and credit>=fee+history),performance=performance,original_wins=wins[0],unchanged_wins=wins[1],original_ns=med[0],unchanged_ns=med[1],proposal_ns=med[2],local_fee_ns=fee,history_fee_ns=fee+history,credit_ns=credit,future_jobs=49152,selection_ns=d['selection_ns'],qualification_fee_ns=qualification,rollout_allowance_ns=max(subtotals));assert d==decision;expect(('decision',copy),**decision);expect(('decision_cost',copy),**dc)
  for mode in ['control','agent','native']:
   p=run/f'copy-{copy}-{mode}';assert gzip.decompress((p/'control.rc.gz').read_bytes()).strip()==b'0'and table(p/'complete.csv.gz')==[dict(complete='1',errors='0')];jobs=table(p/'jobs.csv.gz');batches=table(p/'batches.csv.gz');groups=defaultdict(list);commands=defaultdict(int);owner_rows=table(p/'owners.csv.gz');owner_count+=len(owner_rows);identities={(int(r['owner_arm']),int(r['worker'])):int(r['map_id'])for r in owner_rows};assert len(identities)==(48 if mode=='agent'else 16 if mode=='control'else 0)and len(set(identities.values()))==len(identities)
   for row in owner_rows:assert int(row['cpu'])==int(row['worker'])%8
   assert len(jobs)==(51456 if mode=='agent'else 49408)
   for row in jobs:
    size=int(row['size']);arm=int(row['owner_arm']);stage=row['stage'];worker=int(row['worker']);version=3 if mode=='native'else 1 if stage=='before'else 2 if mode=='control'else(3 if d['keep_local']else 1)if stage=='production'else arm+1;compiled=int(mode!='native');chunk=128 if version==3 else 16;calls=(size//64+chunk-1)//chunk+3
    assert int(row['version'])==version and int(row['compiled'])==compiled and row['digest']==fixtures[str(size)]and int(row['input_bytes'])==size and int(row['initializations'])==2 and int(row['source_blocks'])==size//64+1+int(size%64>=56)and int(row['commands'])==calls and int(row['failures'])==0
    if stage=='production':assert arm==0 and 0<=int(row['block'])<3072 and size==1<<20
    commands[(stage,arm,worker)]+=calls;requests+=calls*compiled;zeros+=int(row['task_clock_ns'])==0;jobs_total+=1;groups[tuple(row[k]for k in ['stage','size','owner_arm','block','ordinal'])].append(row)
   for row in batches:
    key=tuple(row[k]for k in ['stage','size','owner_arm','block','ordinal']);parts=groups[key];assert len(parts)==int(row['jobs'])==16 and {int(r['worker'])for r in parts}==set(range(16))and sum(int(r['task_clock_ns'])for r in parts)==int(row['task_clock_ns'])and int(row['job_ns'])==int(row['batch_ns'])//16;groups_total+=1
   assert len(batches)==(3216 if mode=='agent'else 3088)and len(groups)==len(batches)
   prod=[r for r in batches if r['stage']=='production'];assert len(prod)==3072 and {int(r['block'])for r in prod}==set(range(3072));wall=sum(int(r['batch_ns'])for r in prod);cpu=sum(int(r['task_clock_ns'])for r in prod);prices[copy,mode]=(wall,cpu);version=3 if mode=='native'else 2 if mode=='control'else 3 if d['keep_local']else 1
   expect(('production',copy,mode),jobs=49152,batches=3072,wall_ns=wall,task_clock_ns=cpu,wall_ns_per_job=Fraction(wall,49152),CPU_ns_per_job=Fraction(cpu,49152),requests=sum(commands['production',0,w]for w in range(16)),version=version)
   if mode!='native':
    starts={int(r['worker']):r for r in table(p/'production-start.csv.gz')};ends={int(r['worker']):r for r in table(p/'production-end.csv.gz')};assert set(starts)==set(ends)==set(range(16))
    for w in range(16):
     a,b=starts[w],ends[w];assert int(a['map_id'])==int(b['map_id'])==identities[0,w]and int(a['version'])==int(b['version'])==version;before=sum(value for(stage,arm,worker),value in commands.items()if stage!='production'and arm==0 and worker==w);assert int(a['calls'])==before and int(b['calls'])==before+commands['production',0,w]
   if mode=='agent':
    live=table(p/'live-publication.csv.gz');assert len(live)==16
    for row in live:
     w=int(row['worker']);assert int(row['keep'])==d['keep_local']and int(row['map_before'])==int(row['map_after'])==identities[0,w]and int(row['calls_before'])==int(row['calls_after'])==int(starts[w]['calls'])and int(row['calls_before'])>0 and row['state_equal']=='1';expect(('live_owner',copy,w),**{k:int(v)for k,v in row.items()});live_count+=1
   pairs=list(p.glob('state-*-before.bin.gz'));expected_pairs=(32+16*d['keep_local']if mode=='agent'else 16 if mode=='control'else 0);assert len(pairs)==expected_pairs
   for before in pairs:
    after=Path(str(before).replace('-before.bin.gz','-after.bin.gz'));a=gzip.decompress(before.read_bytes());assert a and a==gzip.decompress(after.read_bytes());state_pairs+=1
   transitions=table(p/'transitions.csv.gz');assert len(transitions)==expected_pairs*5
   assert Counter(int(row['operation'])for row in transitions)==Counter({op:expected_pairs for op in range(5)})
   for row in transitions:assert int(row['result'])>=0 and(int(row['operation'])<3 or int(row['result'])==0)
   elapsed=record(run/f'copy-{copy}-{mode}-elapsed.json.gz')['ns'];assert elapsed>0;all_elapsed+=elapsed;guest_ns[copy,mode]=elapsed;expect(('execution',copy,mode),guest_ns=elapsed)
  cost=record(run/f'costs-{copy}.json.gz');assert cost==dict(control_guest_ns=guest_ns[copy,'control'],agent_guest_ns=guest_ns[copy,'agent'],native_guest_ns=guest_ns[copy,'native'],keep=d['keep_local'],shared_preparation_ns=prep['shared_ns'],agent_extra_preparation_ns=prep['agent_extra_ns'],control_total_ns=prep['shared_ns']+guest_ns[copy,'control'],native_total_ns=prep['shared_ns']+guest_ns[copy,'native'],agent_total_ns=prep['shared_ns']+prep['agent_extra_ns']+guest_ns[copy,'agent']);costs_by_copy[copy]=cost
 charged_clock=record(run/'supervisor-exit.json.gz')['elapsed_ns']if(run/'supervisor-exit.json.gz').exists()else record(run/'clock.json.gz')['ns'];remainder=charged_clock-prep['shared_ns']-prep['agent_extra_ns']-all_elapsed;assert remainder>=0
 for copy,cost in costs_by_copy.items():
  agent=cost['agent_total_ns']+remainder;balance=cost['control_total_ns']-agent;expect(('mode_cost',copy),control_ns=cost['control_total_ns'],agent_ns=agent,native_ns=cost['native_total_ns'],unchanged_minus_agent_ns=balance,agent_over_native=Fraction(agent,cost['native_total_ns']),partial_history_ns=history,balance_after_partial_history_ns=balance-history,remainder_charged_ns=remainder)
  a,n=prices[copy,'agent'],prices[copy,'native'];expect(('native_comparison',copy),task_clock_ratio=Fraction(a[1],n[1]),wall_ratio=Fraction(a[0],n[0]))
 first,second=prices[1,'native'],prices[2,'native'];expect(('native_copy_comparison',0),jobs=49152,task_clock_ratio=Fraction(second[1],first[1]),wall_ratio=Fraction(second[0],first[0]))
 counts=dict(postprocessing_charged=int((run/'supervisor-exit.json.gz').exists()),actual_KVM_boots=6,checked_digests=jobs_total,provider_receipts=jobs_total,private_owners=owner_count,retained_proposals=kept,agent_decisions=2,published_exercised_owners=16*kept,proposal_production_jobs=49152*kept,production_jobs=294912,compiled_provider_requests=requests,zero_child_task_clocks=zeros,child_counter_sum_groups=groups_total,global_remainder_ns=remainder,inferred_avoided_loss_credit_ns=0,new_candidates=0)
 for k,v in counts.items():expect(('count',k),value=v)
 for k,v in prep.items():expect(('preparation',k),value=v)
 reference=prep['shared_ns']+sum(guest_ns[copy,'control']for copy in [1,2]);trial_balance=reference-charged_clock
 for metric,value in dict(completed_evaluation_ns=charged_clock,two_unchanged_futures_reference_ns=reference,reference_minus_evaluation_ns=trial_balance,recorded_prior_execution_ns=history,reference_minus_evaluation_and_prior_ns=trial_balance-history).items():expect(('trial_accounting',metric),value=value)
 for metric,value in dict(selected_future_jobs=98304,diagnostic_production_jobs=196608).items():expect(('count',metric),value=value)
 four={r['metric']:int(r['value'])for r in table(Path(plan['baseline_run'])/'report.csv.gz')if r['kind']=='series_accounting'};assert history==four['pre_series_execution_ns']+four['series_evaluation_ns'];series_evaluation=four['series_evaluation_ns']+charged_clock;series_reference=four['reference_ns']+guest_ns[1,'control']+guest_ns[2,'control'];series_balance=series_reference-series_evaluation
 decisions=[{k:int(v)for k,v in table(run/f'copy-{c}-agent/decision.csv.gz')[0].items()}for c in [1,2]];positive=sum(cost['control_total_ns']-cost['agent_total_ns']-remainder>0 for cost in costs_by_copy.values())
 series=dict(source_decisions=four['source_decisions']+2,retained_proposals=four['retained_proposals']+kept,source_speed_passes=four['source_speed_passes']+sum(v['performance']for v in decisions),source_cost_passes=four['source_cost_passes']+sum(v['credit_ns']>=v['local_fee_ns']for v in decisions),positive_standalone_comparisons=four['positive_standalone_comparisons']+positive,actual_source_KVM_attempts=four['actual_source_KVM_attempts']+6,completed_trial_guests=four['completed_trial_guests']+6,setup_attempt_guests=four['setup_attempt_guests'],setup_checked_digests=four['setup_checked_digests'],diagnostic_setup_production_jobs=four['diagnostic_production_jobs']-2*four['selected_future_jobs'],completed_trial_checked_digests=four['completed_trial_checked_digests']+jobs_total,completed_trial_production_jobs=four['completed_trial_production_jobs']+294912,completed_trial_CPU_sum_groups=four['completed_trial_CPU_sum_groups']+groups_total,completed_trial_compiled_provider_requests=four['completed_trial_compiled_provider_requests']+requests,selected_future_jobs=four['selected_future_jobs']+98304,diagnostic_production_jobs=four['diagnostic_production_jobs']+196608,proposal_production_jobs=four['proposal_production_jobs']+49152*kept,published_exercised_owners=four['published_exercised_owners']+16*kept,series_evaluation_ns=series_evaluation,reference_ns=series_reference,series_balance_ns=series_balance,pre_series_execution_ns=four['pre_series_execution_ns'],balance_after_recorded_prefix_ns=series_balance-four['pre_series_execution_ns'],nested_history_charged_once=1,standalone_balances_not_summed=1)
 for metric,value in series.items():expect(('series_accounting',metric),value=value)
 for metric,value in dict(application_files_equal=12,selector_only_population_guard_changed=1,controller_only_population_and_batch_count_changed=1).items():expect(('count',metric),value=value)

 seen=set()
 for row in rows:
  kind=row['kind'];copy=int(row['copy'])if row['copy']else 0
  key=(kind,row['metric'])if kind in['count','preparation','trial_accounting','series_accounting']else(kind,copy,int(row['worker']))if kind=='live_owner'else(kind,copy,row['mode'])if kind in['production','execution']else(kind,copy)
  assert key not in seen and key in expected;seen.add(key)
  for field,value in expected[key].items():
   numeric+=1
   if isinstance(value,int):assert int(row[field])==value,(key,field,row[field],value)
   else:assert math.isclose(float(row[field]),float(value),rel_tol=2e-12,abs_tol=1e-6),(key,field,row[field],str(value))
 assert seen==set(expected)and jobs_total==300544 and groups_total==18784 and owner_count==128 and live_count==32
 wanted={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so'};frozen={}
 with tarfile.open(Path(plan['source_run'])/'work.tar.gz','r|gz')as archive:
  for m in archive:
   if m.name in {'work/'+n for n in wanted}:frozen[Path(m.name).name]=archive.extractfile(m).read()
 assert set(frozen)==wanted;members=0;equal=set()
 with tarfile.open(run/'work.tar.gz','r|gz')as archive:
  for m in archive:
   if not m.isfile():continue
   data=archive.extractfile(m).read();assert(run/m.name).read_bytes()==data;members+=1
   if Path(m.name).name in frozen:assert data==frozen[Path(m.name).name];equal.add(Path(m.name).name)
 assert equal==wanted
 reference_controller=gzip.decompress((Path(plan['baseline_run'])/'control.cpp.gz').read_bytes());controller=gzip.decompress((run/'control.cpp.gz').read_bytes())
 edits={'count!=6144':'count!=3072','std::unique_ptr<component>,8>':'std::unique_ptr<component>,16>','pos<8':'pos<16','?pos:7-pos':'?pos:15-pos',"<<worker<<'\\n';}":"<<worker%8<<'\\n';}",'std::array<pid_t,8>':'std::array<pid_t,16>','std::array<int,8>':'std::array<int,16>','std::array<unsigned long long,8>':'std::array<unsigned long long,16>','slot<8':'slot<16','?slot:7-slot':'?slot:15-slot','CPU_SET(worker,&affinity)':'CPU_SET(worker%8,&affinity)','const char tokens[8]={1,1,1,1,1,1,1,1}':'const char tokens[16]={1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1}','write(release[1],tokens,8)!=8':'write(release[1],tokens,16)!=16','<<",8,"':'<<",16,"','<<elapsed/8':'<<elapsed/16','count*8ULL':'count*16ULL','worker<8':'worker<16'}
 expected_controller=reference_controller.decode()
 for before,after in edits.items():assert before in expected_controller;expected_controller=expected_controller.replace(before,after)
 assert controller==expected_controller.encode()
 assert gzip.decompress((run/'select.cpp.gz').read_bytes()).replace(b'jobs!=16',b'jobs!=8')==gzip.decompress((Path(plan['baseline_run'])/'select.cpp.gz').read_bytes())
 applications=record(run/'application-inputs.json.gz');assert len(applications['names'])==12
 for name in applications['names']:
  expected_app=(Path(applications['source'])/name).read_bytes()
  for c in [1,2]:
   for mode in ['control','agent','native']:assert(run/f'work/copy-{c}-{mode}-guest/fs'/name).read_bytes()==expected_app
 (run/'six-case-source-controls.json.gz').write_bytes(gzip.compress(__import__('json').dumps(four).encode()))
 proof=dict(postprocessing_charged=(run/'supervisor-exit.json.gz').exists(),actual_KVM_attempts=6,checked_digests=jobs_total,provider_receipts=jobs_total,private_owners=owner_count,production_jobs=294912,retained_proposals=kept,published_exercised_owners=16*kept,proposal_production_jobs=49152*kept,compiled_provider_requests=requests,child_counter_sum_groups=groups_total,zero_child_task_clocks=zeros,owner_state_pairs_equal=state_pairs,live_owner_rows=32,production_requests_reconciled=True,input_artifacts_equal=7,closed_archive_files_equal=members,independent_numeric_fields=numeric,new_agent_decisions=2,new_candidates=0,inferred_avoided_loss_credit_ns=0,partial_history_ns=history,completed_evaluation_ns=charged_clock,two_unchanged_futures_reference_ns=reference,trial_balance_ns=trial_balance,trial_balance_after_recorded_prefix_ns=trial_balance-history,selected_future_jobs=98304,diagnostic_production_jobs=196608,application_files_equal=12,selector_only_population_guard_changed=True,controller_only_population_and_batch_count_changed=True,six_case_decisions=series['source_decisions'],six_case_keeps=series['retained_proposals'],six_case_evaluation_ns=series_evaluation,six_case_reference_ns=series_reference,six_case_balance_ns=series_balance,six_case_prefix_balance_ns=series['balance_after_recorded_prefix_ns'],six_case_history_charged_once=True)
 (run/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.run,a.report)
