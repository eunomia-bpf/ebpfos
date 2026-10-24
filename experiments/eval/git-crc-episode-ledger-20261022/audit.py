#!/usr/bin/env python3
"""Independently read calibration blocks, paired futures and measured fees."""
import argparse,csv,gzip,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def audit(raw,report):
 plan=record(raw/'plan.json.gz')
 with report.open()as stream:rows=list(csv.DictReader(stream))
 episodes={(r['cohort'],int(r['copy'])):r for r in rows if r['kind']=='episode'};assert len(episodes)==2*len(plan['sources'])
 numeric=flags=snapshots=kept=positive=changed=jobs=windows=guests=outputs=boundaries=audit_positive=history_positive=0
 def compare(saved,origin):
  nonlocal snapshots
  assert gzip.decompress(saved.read_bytes())==gzip.decompress(origin.read_bytes()),str(saved);snapshots+=1
 def numbers(target,expected):
  nonlocal numeric
  for key,value in expected.items():assert int(target[key])==value,(target.get('cohort'),target.get('copy'),key);numeric+=1
 unknown_fields=['realized_savings_ns','future_reference_ns','future_selected_ns','observed_rollout_overhead_ns','observed_bounded_net_ns','observed_audit_ns','audit_inclusive_net_ns','audit_and_history_net_ns','future_beneficial','predicted_minus_observed_margin_ns','dominant_absolute_error_component','savings_prediction_error_ns','qualification_fee_error_ns','rollout_allowance_error_ns']
 for source in plan['sources']:
  name=source['cohort'];base=raw/name;origin=Path(source['source_run']);child=origin/source['child'];width=source['jobs_per_timed_window'];field='job_ns'if width==1 else'batch_ns';source_plan=record(base/'source-plan.json.gz');horizon=source_plan['future_jobs'];history=source_plan['historical_charge_ns']
  for saved,target in [('state.json.gz',origin/'state.json.gz'),('report.csv.gz',origin/'report.csv.gz'),('source-plan.json.gz',child/'plan.json.gz')]:compare(base/saved,target)
  state=record(base/'state.json.gz');assert state['complete'];counts={r['metric']:int(r['value'])for r in table(base/'report.csv.gz')if r['kind']=='proposal_count'};guests+=state['KVM_boots'];outputs+=counts['checked_Git_jobs'];boundaries+=counts['CRC_boundaries']
  source_row=next(r for r in rows if r['kind']=='source'and r['cohort']==name);numbers(source_row,dict(jobs_per_timed_window=width,declared_future_jobs=horizon,source_KVM_guests=state['KVM_boots'],source_Git_outputs=counts['checked_Git_jobs'],source_CRC_boundaries=counts['CRC_boundaries']))
  for copy in [1,2]:
   ep=base/f'copy-{copy}';target=episodes[name,copy];d=table(ep/'decision.csv.gz')[0];cost=record(ep/'costs.json.gz');cal=table(ep/'calibration.csv.gz');keep=int(d['keep_reuse'])
   for filename in ['decision.csv.gz','costs.json.gz']:compare(ep/filename,child/f'{source["case"]}-{copy}'/filename)
   for stage in ['calibration']+(['future']if keep else[]):compare(ep/(stage+'.csv.gz'),child/f'{source["case"]}-{stage}-{copy}'/('jobs.csv.gz'if width==1 else'batches.csv.gz'))
   prices={p:[]for p in ['base','unchanged','proposal']}
   for r in cal:
    if r['role']=='calibration':prices[r['phase']].append((int(r['block']),int(r['job_ns'])))
   assert all(sorted(b for b,v in a)==list(range(32))for a in prices.values());values={p:[v for b,v in sorted(a)]for p,a in prices.items()};medians={p:sorted(v)[len(v)//2]for p,v in values.items()};wins={p:sum(20*v<=19*r for v,r in zip(values['proposal'],values[p]))for p in ['base','unchanged']}
   perf=int(20*medians['proposal']<=19*min(medians['base'],medians['unchanged'])and all(n>=24 for n in wins.values()));credit=max(0,min(medians['base'],medians['unchanged'])-medians['proposal'])*horizon
   fee=int(d['reuse_fee_used_ns']);allowance=int(d.get('rollout_allowance_ns',0));qfee=int(d.get('qualification_fee_used_ns',fee));assert fee==qfee+allowance and keep==int(perf and credit>=fee)
   qual=cost['shared_preparation_ns']+cost['calibration_wall_ns']+cost['decision_wall_ns'];shadow=int(perf and credit>=qfee);changed+=shadow!=keep
   numbers(target,dict(jobs_per_timed_window=width,declared_future_jobs=horizon,performance=perf,keep=keep,history_keep=int(d['keep_history']),qualification_only_shadow_keep=shadow,changed_by_rollout_allowance=int(shadow!=keep),executed_future_jobs=horizon*keep,matched_timing_windows=horizon//width*keep,original_median_ns_per_job=medians['base'],unchanged_median_ns_per_job=medians['unchanged'],proposal_median_ns_per_job=medians['proposal'],original_wins=wins['base'],unchanged_wins=wins['unchanged'],projected_credit_ns=credit,qualification_fee_ns=qfee,rollout_allowance_ns=allowance,decision_fee_ns=fee,predicted_margin_ns=credit-fee,qualification_actual_ns=qual,observed_qualification_spend_ns=qual,historical_charge_ns=history));assert target['future_observed']==str(bool(keep));flags+=1
   if not keep:
    assert cost['future_skipped']and cost['future_wall_ns']==0 and not(ep/'future.csv.gz').exists();assert all(target[k]==''for k in unknown_fields);assert target['classification']=='rejected; future unobserved';flags+=len(unknown_fields)+1;continue
   future=table(ep/'future.csv.gz');paired={p:sorted((int(r['block']),int(r[field]))for r in future if r['role']==p)for p in ['reference','selected']};n=horizon//width
   assert all([b for b,v in a]==list(range(n))for a in paired.values());reference=sum(v for b,v in paired['reference']);selected=sum(v for b,v in paired['selected']);saving=sum(a[1]-b[1]for a,b in zip(paired['reference'],paired['selected']));native=sum(int(r[field])for r in future if r['role']=='oracle');assert len(future)==2*n+2*(n//16)
   overhead=cost['future_wall_ns']-sum(int(r[field])for r in future);assert overhead>=0;net=saving-qual-overhead;terms=dict(savings_prediction_error_ns=credit-saving,qualification_fee_error_ns=qual-qfee,rollout_allowance_error_ns=overhead-allowance);assert sum(terms.values())==credit-fee-net
   numbers(target,dict(realized_savings_ns=saving,future_reference_ns=reference,future_selected_ns=selected,observed_rollout_overhead_ns=overhead,observed_bounded_net_ns=net,observed_audit_ns=reference+native,audit_inclusive_net_ns=net-reference-native,audit_and_history_net_ns=net-reference-native-history,predicted_minus_observed_margin_ns=credit-fee-net,**terms))
   assert target['future_beneficial']==str(net>=0)and target['classification']==('observed bounded gain'if net>=0 else'observed bounded loss')and target['dominant_absolute_error_component']==max(terms,key=lambda k:abs(terms[k]));flags+=3
   kept+=1;positive+=net>=0;audit_positive+=net-reference-native>=0;history_positive+=net-reference-native-history>=0;jobs+=horizon;windows+=n
 counts={r['metric']:r['value']for r in rows if r['kind']=='count'};numbers(counts,dict(cohorts=len(plan['sources']),episodes=len(episodes),kept_future_observed=kept,bounded_nonnegative=positive,bounded_negative=kept-positive,rejected_future_unobserved=len(episodes)-kept,audit_inclusive_nonnegative=audit_positive,history_inclusive_nonnegative=history_positive,changed_cost_decisions=changed,source_KVM_guests=guests,source_checked_Git_jobs=outputs,source_CRC_boundaries=boundaries,matched_timing_windows=windows,executed_future_jobs=jobs,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0,avoided_loss_credit_ns=0))
 proof=dict(episodes=len(episodes),observed_future_episodes=kept,rejected_future_unknown=len(episodes)-kept,bounded_nonnegative=positive,changed_cost_decisions=changed,independent_numeric_fields=numeric,independent_flags=flags,source_snapshot_payloads_equal=snapshots,source_KVM_guests=guests,source_checked_Git_jobs=outputs,source_CRC_boundaries=boundaries,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path,default=HERE/'results.csv');a=p.parse_args();audit(a.raw.absolute(),a.report)
