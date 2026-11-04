#!/usr/bin/env python3
"""Read real decisions, complete Git outputs, owners and elapsed mode costs."""
import argparse,collections,csv,gzip,json,math,statistics,tarfile,sys
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def audit(raw,report=None):
 plan=record(raw/'plan.json.gz');assert record(raw/'state.json.gz')['complete'];source=Path(plan['source_run']);names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'};inputs=retained_work_members(source,names)
 for name,value in inputs.items():assert(raw/'work'/name).read_bytes()==value
 assert gzip.decompress((raw/'select.cpp.gz').read_bytes())==gzip.decompress((Path(plan['prior_priced_run'])/'select.cpp.gz').read_bytes());assert (raw/'work/select.cpp').read_bytes()==gzip.decompress((raw/'select.cpp.gz').read_bytes())
 assert (raw/'work/control.cpp').read_bytes()==gzip.decompress((ROOT/plan['controller_source']/'control.cpp.gz').read_bytes())
 fixtures=record(raw/'fixtures.json.gz');assert fixtures['calibration']==fixtures['heldout'];assert fixtures['heldout']['source_bytes']==16777216
 retained=retained_work_members(Path(plan['fixtures']),{'uniform.pack','uniform.expected.idx','uniform.expected.hash'})
 for label in ['calibration','heldout']:
  for suffix in ['.pack','.expected.idx','.expected.hash']:assert (raw/'work'/(label+suffix)).read_bytes()==retained['uniform'+suffix]
 history=record(Path(plan['prior_priced_run'])/'plan.json.gz')['historical_charge_ns']+record(Path(plan['prior_priced_run'])/'clock.json.gz')['ns'];assert plan['partial_historical_charge_ns']==history
 prior=table(raw/'prior-rollout-report.csv.gz');overheads=[int(r['future_overhead_ns'])for r in prior if r['kind']=='qualification_decision'and int(r['future_selected_jobs'])>0];assert len(overheads)==2;allowance=max(overheads);prep=record(raw/'preparation.json.gz');jobs=boundaries=owners=requests=kept=flags=numeric=0;public_crc_calls=0;expected_app={};expected_cost={};expected_decisions={}
 for copy in [1,2]:
  decision=table(raw/f'decision-{copy}.csv.gz')[0];keep=int(decision['keep_reuse']);kept+=keep;cal=table(raw/f'copy-{copy}-calibration/batches.csv.gz');data={(r['role'],r['phase'],int(r['block'])):int(r['job_ns'])for r in cal};assert len(data)==160;med={p:sorted(data['calibration',p,b]for b in range(32))[16]for p in ['base','unchanged','proposal']};wins={p:sum(20*data['calibration','proposal',b]<=19*data['calibration',p,b]for b in range(32))for p in ['base','unchanged']};perf=int(20*med['proposal']<=19*min(med['base'],med['unchanged'])and min(wins.values())>=24);credit=max(0,min(med['base'],med['unchanged'])-med['proposal'])*16384;qual=prep['shared_ns']+prep['agent_extra_ns']+record(raw/f'copy-{copy}-calibration-elapsed.json.gz')['ns']+int(decision['selection_ns']);fee=qual+allowance;assert int(decision['performance'])==perf and int(decision['credit_ns'])==credit and int(decision['qualification_fee_used_ns'])==qual and int(decision['rollout_allowance_ns'])==allowance and int(decision['reuse_fee_used_ns'])==fee and keep==int(perf and credit>=fee);expected_decisions[copy]=decision
  for key,value in dict(original_ns=med['base'],unchanged_ns=med['unchanged'],proposal_ns=med['proposal'],original_wins=wins['base'],unchanged_wins=wins['unchanged'],future_jobs=16384,history_fee_used_ns=fee+plan['partial_historical_charge_ns'],keep_history=int(perf and credit>=fee+plan['partial_historical_charge_ns']),keep_without_rollout_allowance=int(perf and credit>=qual),prior_rollout_episodes=len(overheads)).items():assert int(decision[key])==value,key
  costs=record(raw/f'costs-{copy}.json.gz');base=prep['shared_ns']+record(raw/f'copy-{copy}-control-elapsed.json.gz')['ns'];native=prep['shared_ns']+record(raw/f'copy-{copy}-native-elapsed.json.gz')['ns'];agent=prep['shared_ns']+prep['agent_extra_ns']+record(raw/f'copy-{copy}-calibration-elapsed.json.gz')['ns']+record(raw/f'decision-{copy}.json.gz')['elapsed_ns']+record(raw/f'copy-{copy}-deploy-elapsed.json.gz')['ns']
  # selector timing receipt excludes only its tiny return-to-caller bookkeeping;
  # the charged enclosing selection interval must include the command interval.
  assert costs['selection_wall_ns']>=record(raw/f'decision-{copy}.json.gz')['elapsed_ns'];agent+=costs['selection_wall_ns']-record(raw/f'decision-{copy}.json.gz')['elapsed_ns'];assert costs['baseline_total_ns']==base and costs['native_total_ns']==native and costs['agent_total_ns']==agent;expected_cost[copy]=costs
  for mode in ['control','calibration','deploy','native']:
   guest=raw/f'copy-{copy}-{mode}';assert gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()==b'0'and table(guest/'complete.csv.gz')==[dict(complete='1',errors='0')];assert table(guest/'clock.csv.gz')==[dict(start='hpet',end='hpet')]and table(guest/'capacity.csv.gz')==[dict(online_cpus='8',callers='8')];a=table(guest/'owners.csv.gz');expected_owners=24 if mode=='calibration'else 0 if mode=='native'else 8;assert len(a)==expected_owners and len({r['map_id']for r in a})==len(a);owners+=len(a)
   checks=list(guest.glob('checks-*.csv.gz'))
   for p in checks:
    c=table(p);assert all(r['expected']==r['result']for r in c);boundaries+=len(c)
   job_rows=table(guest/'jobs.csv.gz');batch_rows=table(guest/'batches.csv.gz');expected_jobs=1280 if mode=='calibration'else 16384;assert len(job_rows)==expected_jobs;grouped=collections.Counter((r['role'],r['phase'],r['block'])for r in job_rows);assert all(v==8 for v in grouped.values())and len(grouped)==len(batch_rows)
   for r in job_rows:
    expected_hash=fixtures['calibration'if mode=='calibration'else'heldout']['expected_hash'];assert r['hash']==expected_hash and r['index_match']=='1'and int(r['index_bytes'])==1968;compiled=r['role']!='oracle';version=3 if r['phase']=='proposal'else 2 if r['phase']=='unchanged'else 1;assert int(r['compiled'])==int(compiled)and int(r['version'])==version
    if mode!='calibration':assert r['role']==('oracle'if mode=='native'else'selected')and r['phase']==('proposal'if mode=='deploy'and keep else'base')
    if compiled:requests+=int(r['commands']);public_crc_calls+=int(r['calls'])
    jobs+=1
   for r in batch_rows:assert int(r['jobs'])==8 and int(r['job_ns'])==int(r['batch_ns'])//8 and grouped[r['role'],r['phase'],r['block']]==8
   if mode!='calibration':expected_app[copy,mode]=batch_rows
 archives=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as stream:
  for member in stream:
   if member.isfile():assert stream.extractfile(member).read()==(raw/member.name).read_bytes();archives+=1
 prep_phase=prep['shared_ns']+prep['agent_extra_ns'];guest_phase=sum(record(p)['ns']for p in raw.glob('copy-*-elapsed.json.gz'));selection_phase=sum(expected_cost[i]['selection_wall_ns']for i in [1,2]);remainder=record(raw/'clock.json.gz')['ns']-prep_phase-guest_phase-selection_phase;assert remainder>=0
 if report:
  rows=list(csv.DictReader(report.open()));assert int(next(r['value']for r in rows if r['kind']=='run_accounting'and r['metric']=='unassigned_execution_ns'))==remainder
  dec={int(r['copy']):r for r in rows if r['kind']=='decision'};cost={(int(r['copy']),r['metric']):r for r in rows if r['kind']=='mode_cost'};app={(int(r['copy']),r['mode']):r for r in rows if r['kind']=='application'};assert len(app)==6
  for copy in [1,2]:
   for key,value in expected_decisions[copy].items():assert dec[copy][key]==value;numeric+=1
   for key,value in expected_cost[copy].items():assert int(cost[copy,key]['value'])==value;numeric+=1
   row=next(r for r in rows if r['kind']=='mode_difference'and r['copy']==str(copy)and r['metric']=='unchanged_minus_agent_ns');assert int(row['value'])==expected_cost[copy]['baseline_total_ns']-expected_cost[copy]['agent_total_ns'];numeric+=1
   conservative=next(r for r in rows if r['kind']=='mode_difference'and r['copy']==str(copy)and r['metric']=='unchanged_minus_agent_with_full_remainder_ns');assert int(conservative['value'])==expected_cost[copy]['baseline_total_ns']-expected_cost[copy]['agent_total_ns']-remainder;numeric+=1
   assert int(next(r['value']for r in rows if r['kind']=='mode_difference'and r['copy']==str(copy)and r['metric']=='unchanged_minus_agent_and_recorded_partial_history_ns'))==expected_cost[copy]['baseline_total_ns']-expected_cost[copy]['agent_total_ns']-remainder-history;numeric+=1
   assert int(next(r['value']for r in rows if r['kind']=='mode_difference'and r['copy']==str(copy)and r['metric']=='native_minus_agent_with_full_remainder_ns'))==expected_cost[copy]['native_total_ns']-expected_cost[copy]['agent_total_ns']-remainder;numeric+=1
   assert math.isclose(float(next(r['value']for r in rows if r['kind']=='mode_ratio'and r['copy']==str(copy))),float(F(expected_cost[copy]['agent_total_ns']+remainder,expected_cost[copy]['native_total_ns'])),rel_tol=1e-12);numeric+=1
   assert int(next(r['value']for r in rows if r['kind']=='accounting'and r['copy']==str(copy)and r['metric']=='actual_proposal_production_jobs'))==int(expected_decisions[copy]['keep_reuse'])*16384
   assert next(r['value']for r in rows if r['kind']=='accounting'and r['copy']==str(copy)and r['metric']=='inferred_avoided_loss_credit_ns')=='0'
   n={int(r['block']):int(r['batch_ns'])for r in expected_app[copy,'native']}
   for mode in ['control','deploy','native']:
    data=expected_app[copy,mode];v=[int(r['batch_ns'])for r in data];ratios=sorted(F(int(r['batch_ns']),n[int(r['block'])])for r in data);expected=dict(batch_sum_ns=sum(v),batch_median_ns=statistics.median(v),paired_native_ratio_median=statistics.median(ratios),paired_native_ratio_p95=ratios[1945])
    for key,value in expected.items():assert math.isclose(float(app[copy,mode][key]),float(value),rel_tol=1e-12);numeric+=1
 proof=dict(unassigned_execution_ns=remainder,actual_KVM_attempts=record(raw/'state.json.gz')['KVM_boots'],Git_outputs=jobs,CRC_boundaries=boundaries,independent_owner_contexts=owners,compiled_provider_requests=requests,compiled_public_crc_calls=public_crc_calls,new_agent_decisions=2,retained_proposals=kept,actual_proposal_production_jobs=16384*kept,new_candidates=0,inferred_avoided_loss_credit_ns=0,input_artifacts_byte_equal=len(inputs),archive_files_byte_equal=archives,independent_numeric_fields=numeric,retained_uniform_source_bytes=16777216,recorded_partial_historical_charge_ns=history,controller_byte_equal=True,retained_uniform_fixture_files_equal=6,rollout_allowance_ns=allowance)
 if report:
  counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
  for key,value in proof.items():
   if key!='independent_numeric_fields':assert counts[key]==str(value),key
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
