#!/usr/bin/env python3
"""Independently recompute prediction errors from frozen timing windows."""
import argparse,csv,gzip,json,math
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def audit(raw,report):
 plan=record(raw/'plan.json.gz')
 with report.open()as stream:output=list(csv.DictReader(stream))
 episodes={(r['cohort'],int(r['copy'])):r for r in output if r['kind']=='episode'};assert len(episodes)==14
 numeric=flags=snapshots=observed=positive=unknown=dominant_rollout=total_windows=total_jobs=0;source_guests=source_outputs=source_boundaries=0
 def compare(saved,source):
  nonlocal snapshots
  assert gzip.decompress(saved.read_bytes())==gzip.decompress(source.read_bytes()),str(saved);snapshots+=1
 for source in plan['sources']:
  name=source['cohort'];base=raw/name;origin=Path(source['source_run']);child=origin/source['child'];width=source['jobs_per_timed_window'];time_field='batch_ns'if width==8 else'job_ns'
  for saved,target in [('state.json.gz',origin/'state.json.gz'),('report.csv.gz',origin/'report.csv.gz'),('source-plan.json.gz',child/'plan.json.gz')]:compare(base/saved,target)
  primary={r['metric']:int(r['value'])for r in table(base/'report.csv.gz')if r['kind']=='proposal_count'};source_guests+=record(base/'state.json.gz')['KVM_boots'];source_outputs+=primary['checked_Git_jobs'];source_boundaries+=primary['CRC_boundaries']
  for copy in [1,2]:
   ep=base/f'copy-{copy}';target=episodes[name,copy];d=table(ep/'decision.csv.gz')[0];cost=record(ep/'costs.json.gz');cal=table(ep/'calibration.csv.gz');keep=int(d['keep_reuse'])
   for filename in ['decision.csv.gz','costs.json.gz']:compare(ep/filename,child/f'{source["case"]}-{copy}'/filename)
   for stage in ['calibration']+(['future']if keep else[]):compare(ep/(stage+'.csv.gz'),child/f'{source["case"]}-{stage}-{copy}'/('batches.csv.gz'if width==8 else'jobs.csv.gz'))
   indexes={phase:[]for phase in ['base','unchanged','proposal']}
   for r in cal:
    if r['role']=='calibration':indexes[r['phase']].append(int(r['job_ns']))
   assert all(len(v)==32 for v in indexes.values());prices={k:sorted(v)[16]for k,v in indexes.items()};credit=max(0,min(prices['base'],prices['unchanged'])-prices['proposal'])*8192
   qual=sum(cost[k]for k in ['shared_preparation_ns','calibration_wall_ns','decision_wall_ns']);fee=int(d['reuse_fee_used_ns']);saving=overhead=ref=native=0;windows=0
   if keep:
    future=table(ep/'future.csv.gz');reference=[int(r[time_field])for r in sorted(future,key=lambda r:int(r['block']))if r['role']=='reference'];selected=[int(r[time_field])for r in sorted(future,key=lambda r:int(r['block']))if r['role']=='selected'];windows=8192//width;assert len(reference)==len(selected)==windows
    saving=sum(a-b for a,b in zip(reference,selected));ref=sum(reference);native=sum(int(r[time_field])for r in future if r['role']=='oracle');overhead=cost['future_wall_ns']-sum(int(r[time_field])for r in future);observed+=1;total_windows+=windows;total_jobs+=8192
   else:unknown+=1
   net=saving-qual-overhead;expected=dict(jobs_per_timed_window=width,keep=keep,executed_future_jobs=8192*keep,matched_timing_windows=windows,projected_credit_ns=credit,decision_fee_ns=fee,predicted_margin_ns=credit-fee,qualification_actual_ns=qual,realized_savings_ns=saving,future_overhead_ns=overhead,observed_episode_net_ns=net)
   for key,value in expected.items():assert int(target[key])==value,(name,copy,key);numeric+=1
   assert target['future_observed']==str(bool(keep));flags+=1
   if not keep:
    assert target['future_beneficial']==''and target['savings_prediction_error_ns']==''and int(target['observed_qualification_only_net_ns'])==-qual;flags+=3;continue
   terms=dict(savings_prediction_error_ns=credit-saving,qualification_fee_error_ns=qual-fee,unbudgeted_rollout_overhead_ns=overhead);gap=sum(terms.values());assert gap==credit-fee-net
   for key,value in terms.items():assert int(target[key])==value;numeric+=1
   assert int(target['predicted_minus_observed_margin_ns'])==gap;numeric+=1
   assert int(target['audit_inclusive_net_ns'])==net-ref-native;numeric+=1
   history=record(base/'source-plan.json.gz')['historical_charge_ns'];assert int(target['audit_and_history_net_ns'])==net-ref-native-history;numeric+=1
   fraction=Fraction(max(0,-net),overhead)if overhead else None
   if fraction is not None:assert math.isclose(float(target['required_fraction_of_rollout_overhead_cut']),float(fraction),rel_tol=1e-12);numeric+=1
   dominant=max(terms,key=lambda k:abs(terms[k]));assert target['dominant_absolute_error_component']==dominant and target['future_beneficial']==str(net>=0);flags+=2;dominant_rollout+=dominant=='unbudgeted_rollout_overhead_ns';positive+=net>=0
 counts={r['metric']:int(r['value'])for r in output if r['kind']=='count'};assert counts['retained_episodes']==observed and counts['retained_bounded_nonnegative']==positive and counts['rejected_future_unobserved']==unknown and counts['matched_timing_windows']==total_windows and counts['executed_future_jobs']==total_jobs
 assert counts['source_KVM_guests']==source_guests and counts['source_checked_Git_jobs']==source_outputs and counts['source_CRC_boundaries']==source_boundaries and counts['new_KVM_boots']==counts['new_agent_credit_ns']==0
 result=dict(episodes=14,observed_future_episodes=observed,rejected_future_unknown=unknown,retained_bounded_nonnegative=positive,rollout_dominant_episodes=dominant_rollout,independent_numeric_fields=numeric,independent_classification_flags=flags,source_snapshot_payloads_equal=snapshots,new_KVM_boots=0)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()));print(json.dumps(result));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path,default=HERE/'results.csv');a=p.parse_args();audit(a.raw.absolute(),a.report)
