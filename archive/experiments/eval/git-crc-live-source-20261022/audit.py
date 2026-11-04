#!/usr/bin/env python3
"""Read actual policy decisions, live-owner state, complete outputs and wall costs."""
import argparse,collections,csv,gzip,json,math,statistics,sys,tarfile
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')if p.suffix=='.gz'else p.open()))
def audit(raw,report=None):
 plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');assert state['complete']and state['KVM_boots']==6
 names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'};inputs=retained_work_members(Path(plan['source_run']),names)
 for name,value in inputs.items():assert(raw/'work'/name).read_bytes()==value
 assert gzip.decompress((raw/'select.cpp.gz').read_bytes())==gzip.decompress((Path(plan['prior_priced_run'])/'select.cpp.gz').read_bytes());assert(raw/'work/select.cpp').read_bytes()==gzip.decompress((raw/'select.cpp.gz').read_bytes())
 fixtures=record(raw/'fixtures.json.gz');first=record(raw/'calibration-source-files.json.gz');second=record(raw/'heldout-source-files.json.gz');assert len(first)==len(second)==32 and not{r['path']for r in first}&{r['path']for r in second};assert fixtures['calibration']['expected_hash']!=fixtures['heldout']['expected_hash']
 for label,key in [('calibration','calibration_fixtures'),('heldout','heldout_fixtures')]:
  source=Path(plan[key]);assert record(source/'source-files.json.gz')==(first if label=='calibration'else second);pack=retained_work_members(source,{'source/input.pack','source/expected.idx','source/expected.hash'})
  for suffix,original in [('.pack','source/input.pack'),('.expected.idx','source/expected.idx'),('.expected.hash','source/expected.hash')]:assert(raw/'work'/(label+suffix)).read_bytes()==pack[original]
 history=record(Path(plan['prior_priced_run'])/'plan.json.gz')['historical_charge_ns']+record(Path(plan['prior_priced_run'])/'clock.json.gz')['ns'];assert history==plan['partial_historical_charge_ns'];prior=table(raw/'prior-rollout-report.csv.gz');overheads=[int(r['future_overhead_ns'])for r in prior if r['kind']=='qualification_decision'and int(r['future_selected_jobs'])>0];allowance=max(overheads);prep=record(raw/'preparation.json.gz');jobs=boundaries=owners=requests=api_calls=kept=live_count=numeric=0;app={};costs={};decisions={};lives={};ends={}
 for copy in [1,2]:
  agent=raw/f'copy-{copy}-agent';decision=table(agent/'decision.csv.gz')[0];assert table(raw/f'decision-{copy}.csv.gz')==[decision];keep=int(decision['keep_reuse']);kept+=keep;cal=[r for r in table(agent/'batches.csv.gz')if r['role']=='calibration'];idx={(r['phase'],int(r['block'])):int(r['job_ns'])for r in cal};assert len(idx)==96
  med={p:sorted(idx[p,b]for b in range(32))[16]for p in ['base','unchanged','proposal']};wins={p:sum(20*idx['proposal',b]<=19*idx[p,b]for b in range(32))for p in ['base','unchanged']};perf=int(20*med['proposal']<=19*min(med['base'],med['unchanged'])and min(wins.values())>=24);credit=max(0,min(med['base'],med['unchanged'])-med['proposal'])*16384;local=table(agent/'decision-cost.csv.gz')[0];assert int(local['prefix_cost_ns'])==prep['shared_ns']+prep['agent_extra_ns']and local['prediction_excludes_pre_main_boot']=='1';qual=int(local['prefix_cost_ns'])+int(local['local_qualification_ns'])+int(decision['selection_ns']);assert int(local['local_qualification_ns'])>=sum(int(r['batch_ns'])for r in table(agent/'batches.csv.gz')if r['role']!='selected');fee=qual+allowance
  expected=dict(performance=perf,credit_ns=credit,qualification_fee_used_ns=qual,rollout_allowance_ns=allowance,reuse_fee_used_ns=fee,keep_reuse=int(perf and credit>=fee),original_ns=med['base'],unchanged_ns=med['unchanged'],proposal_ns=med['proposal'],original_wins=wins['base'],unchanged_wins=wins['unchanged'],future_jobs=16384,history_fee_used_ns=fee+history,keep_history=int(perf and credit>=fee+history),keep_without_rollout_allowance=int(perf and credit>=qual),prior_rollout_episodes=len(overheads))
  for key,value in expected.items():assert int(decision[key])==value,(copy,key)
  decisions[copy]=decision;cost=record(raw/f'costs-{copy}.json.gz');expected_cost=dict(control_guest_ns=record(raw/f'copy-{copy}-control-elapsed.json.gz')['ns'],agent_guest_ns=record(raw/f'copy-{copy}-agent-elapsed.json.gz')['ns'],native_guest_ns=record(raw/f'copy-{copy}-native-elapsed.json.gz')['ns'],keep=keep,shared_preparation_ns=prep['shared_ns'],agent_extra_preparation_ns=prep['agent_extra_ns']);expected_cost.update(baseline_total_ns=prep['shared_ns']+expected_cost['control_guest_ns'],agent_total_ns=prep['shared_ns']+prep['agent_extra_ns']+expected_cost['agent_guest_ns'],native_total_ns=prep['shared_ns']+expected_cost['native_guest_ns']);assert cost==expected_cost;costs[copy]=cost
  for mode in ['control','agent','native']:
   guest=raw/f'copy-{copy}-{mode}';assert gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()==b'0'and table(guest/'complete.csv.gz')==[dict(complete='1',errors='0')];assert table(guest/'clock.csv.gz')==[dict(start='hpet',end='hpet')]and table(guest/'capacity.csv.gz')==[dict(online_cpus='8',callers='8')];owner_rows=table(guest/'owners.csv.gz');assert len(owner_rows)==(24 if mode=='agent'else 8 if mode=='control'else 0)and len({r['map_id']for r in owner_rows})==len(owner_rows);owners+=len(owner_rows)
   for path in guest.glob('checks-*.csv.gz'):
    c=table(path);assert all(r['expected']==r['result']and int(r['version'])==(3 if r['phase']=='proposal'else 2 if r['phase']=='unchanged'else 1)for r in c);boundaries+=len(c)
   batch_rows=table(guest/'batches.csv.gz');job_rows=table(guest/'jobs.csv.gz');assert len(job_rows)==(17664 if mode=='agent'else 16384);grouped=collections.Counter((r['role'],r['phase'],r['block'])for r in job_rows);assert len(grouped)==len(batch_rows)and all(v==8 for v in grouped.values())
   for r in job_rows:
    expected_pack='calibration'if mode=='agent'and r['role']!='selected'else'heldout';assert r['pack']==expected_pack;assert r['hash']==fixtures[expected_pack]['expected_hash']and r['index_match']=='1'and int(r['index_bytes'])==1968;compiled=r['role']!='oracle';version=3 if r['phase']=='proposal'else 2 if r['phase']=='unchanged'else 1;assert int(r['compiled'])==int(compiled)and int(r['version'])==version
    if mode!='agent'or r['role']=='selected':assert r['role']==('oracle'if mode=='native'else'selected')and r['phase']==('proposal'if mode=='agent'and keep else'base')
    if compiled:requests+=int(r['commands']);api_calls+=int(r['calls'])
    jobs+=1
   for r in batch_rows:assert int(r['jobs'])==8 and int(r['job_ns'])==int(r['batch_ns'])//8 and grouped[r['role'],r['phase'],r['block']]==8
   production=[r for r in batch_rows if mode=='native'or r['role']=='selected'];assert len(production)==2048 and {int(r['block'])for r in production}==set(range(2048));app[copy,mode]=production
   if mode=='agent':
    live=table(guest/'live-publication.csv.gz');end=table(guest/'live-end.csv.gz');assert len(live)==len(end)==8 and {int(r['worker'])for r in live}==set(range(8));lives[copy]=live;ends[copy]=end;initial={r['worker']:r for r in owner_rows if r['phase']=='base'};final={r['worker']:r for r in end}
    for r in live:
     worker=r['worker'];assert int(r['keep'])==keep and r['map_id_before']==r['map_id_after']==initial[worker]['map_id']==final[worker]['map_id'];assert r['crc_before']==r['crc_after']and r['calls_before']==r['calls_after']and int(r['calls_before'])>40;commands=sum(int(j['commands'])for j in job_rows if j['role']=='selected'and j['worker']==worker);assert int(final[worker]['calls'])==int(r['calls_after'])+40*keep+commands
     transitions=table(guest/f'transitions-base-{worker}.csv.gz');assert [(x['phase'],int(x['operation']))for x in transitions]==([('proposal',i)for i in [0,1,2]]+[('restore',i)for i in [3,4]]if keep else[])
     for t in transitions[:3]:assert int(t['result'])>=0 and t['crc']==r['crc_before']and t['calls']==r['calls_before']
     live_count+=1
 archives=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as stream:
  for member in stream:
   if member.isfile():assert stream.extractfile(member).read()==(raw/member.name).read_bytes();archives+=1
 remainder=record(raw/'clock.json.gz')['ns']-prep['shared_ns']-prep['agent_extra_ns']-sum(record(p)['ns']for p in raw.glob('copy-*-elapsed.json.gz'));assert remainder>=0
 if report:
  rows=table(report);reported_dec={int(r['copy']):r for r in rows if r['kind']=='decision'};reported_cost={(int(r['copy']),r['metric']):r for r in rows if r['kind']=='mode_cost'};reported_diff={(int(r['copy']),r['metric']):r for r in rows if r['kind']=='mode_difference'};reported_app={(int(r['copy']),r['mode']):r for r in rows if r['kind']=='application'}
  for copy in [1,2]:
   for key,value in decisions[copy].items():assert reported_dec[copy][key]==value;numeric+=1
   for key,value in costs[copy].items():assert int(reported_cost[copy,key]['value'])==value;numeric+=1
   cost=costs[copy];balance=cost['baseline_total_ns']-cost['agent_total_ns']-remainder;values=dict(unchanged_minus_agent_with_full_remainder_ns=balance,native_minus_agent_with_full_remainder_ns=cost['native_total_ns']-cost['agent_total_ns']-remainder,unchanged_minus_agent_and_recorded_partial_history_ns=balance-history,actual_proposal_production_jobs=16384*int(decisions[copy]['keep_reuse']),inferred_avoided_loss_credit_ns=0,agent_over_native_ratio=F(cost['agent_total_ns']+remainder,cost['native_total_ns']))
   for key,value in values.items():assert math.isclose(float(reported_diff[copy,key]['value']),float(value),rel_tol=1e-12);numeric+=1
   native={int(r['block']):int(r['batch_ns'])for r in app[copy,'native']}
   for mode in ['control','agent','native']:
    measured=app[copy,mode];v=[int(r['batch_ns'])for r in measured];ratios=sorted(F(int(r['batch_ns']),native[int(r['block'])])for r in measured)
    for key,value in dict(batches=2048,jobs=16384,batch_sum_ns=sum(v),batch_median_ns=statistics.median(v),paired_native_ratio_median=statistics.median(ratios),paired_native_ratio_p95=ratios[1945]).items():assert math.isclose(float(reported_app[copy,mode][key]),float(value),rel_tol=1e-12);numeric+=1
   for kind,expected in [('live_publication',lives[copy]),('live_end',ends[copy])]:
    actual=[r for r in rows if r['kind']==kind and r['copy']==str(copy)];assert len(actual)==8
    for a,b in zip(actual,expected):
     for key,value in b.items():assert a[key]==value;numeric+=1
 proof=dict(unassigned_execution_ns=remainder,actual_KVM_attempts=6,Git_outputs=jobs,CRC_boundaries=boundaries,independent_owner_contexts=owners,compiled_provider_requests=requests,compiled_public_crc_calls=api_calls,new_agent_decisions=2,retained_proposals=kept,actual_proposal_production_jobs=16384*kept,live_owner_rows=live_count,published_exercised_owners=8*kept,new_candidates=0,inferred_avoided_loss_credit_ns=0,input_artifacts_byte_equal=len(inputs),archive_files_byte_equal=archives,independent_numeric_fields=numeric,retained_source_bytes_per_pack=2097152,disjoint_source_files=64,recorded_partial_historical_charge_ns=history,retained_source_fixture_files_equal=6,rollout_allowance_ns=allowance,selector_source_byte_equal=True,production_calls_reconciled_with_original_owners=True)
 if report:
  counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
  for key,value in proof.items():
   if key!='independent_numeric_fields':assert counts[key]==str(value),key
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
