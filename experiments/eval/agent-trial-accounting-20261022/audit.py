#!/usr/bin/env python3
"""Recompute trial balances without summing overlapping wall intervals."""
import argparse,ast,csv,gzip,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def audit(raw,report):
 plan=record(raw/'plan.json.gz');rows=list(csv.DictReader(report.open()));ledger=table(raw/'ledger-report.csv.gz');trials={r['cohort']:r for r in rows if r['kind']=='trial'};ep={(r['cohort'],int(r['copy'])):r for r in rows if r['kind']=='episode'};numeric=snapshots=fields_unknown=sequential=retained=positive=available=all_in_positive=0
 for s in plan['snapshots']:assert gzip.decompress((raw/s['saved']).read_bytes())==gzip.decompress(Path(s['source']).read_bytes()),s['saved'];snapshots+=1
 def check(row,values):
  nonlocal numeric
  for key,value in values.items():assert int(row[key])==value,(row.get('cohort'),key);numeric+=1
 for source in plan['sources']:
  name=source['cohort'];base=raw/name;row=trials[name];p=record(base/'source-plan.json.gz');prep=record(base/'preparation.json.gz');C=record(base/'clock.json.gz')['ns'];parallel=p.get('concurrent_copies',1);T=ast.parse(gzip.decompress((base/'source-run.py.gz').read_bytes()).decode());pools=[n for n in ast.walk(T)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='ThreadPoolExecutor']
  if 'concurrent_copies'not in p:assert not pools
  elif parallel>1:assert pools
  prefix=prep.get('prior_failed_preparation_ns',0)+prep.get('current_authoring_build_prefix_ns',0);R=S=N=cal=dec=future=keeps=0;observed_nets=[]
  for copy in [1,2]:
   e=next(r for r in ledger if r['kind']=='episode'and r['cohort']==name and int(r['copy'])==copy);c=record(base/f'copy-{copy}/costs.json.gz');d=table(base/f'copy-{copy}/decision.csv.gz')[0];keep=int(d['keep_reuse']);assert keep==int(e['keep']);keeps+=keep;assert c['shared_preparation_ns']==prep['ns'];cal+=c['calibration_wall_ns'];dec+=c['decision_wall_ns'];future+=c['future_wall_ns'];check(ep[name,copy],dict(keep=keep,shared_preparation_ns=prep['ns'],calibration_wall_ns=c['calibration_wall_ns'],decision_wall_ns=c['decision_wall_ns'],future_wall_ns=c['future_wall_ns']))
   if not keep:assert c['future_skipped']and not(base/f'copy-{copy}/future.csv.gz').exists()and ep[name,copy]['observed_bounded_episode_net_ns']=='';continue
   data=table(base/f'copy-{copy}/future.csv.gz');width=source['jobs_per_timed_window'];column='job_ns'if width==1 else'batch_ns';n=p['future_jobs']//width;reference={int(v['block']):int(v[column])for v in data if v['role']=='reference'};selected={int(v['block']):int(v[column])for v in data if v['role']=='selected'};assert sorted(reference)==sorted(selected)==list(range(n));a=sum(reference.values());b=sum(selected.values());native=sum(int(v[column])for v in data if v['role']=='oracle');assert len(data)==2*n+2*(n//16);R+=a;S+=b;N+=native
   assert int(e['future_reference_ns'])==a and int(e['future_selected_ns'])==b and int(e['observed_audit_ns'])==a+native;net=a-b-c['qualification_actual_ns']-(c['future_wall_ns']-a-b-native);observed_nets.append(net);check(ep[name,copy],dict(observed_bounded_episode_net_ns=net))
  avail=parallel==1 or keeps==0;check(row,dict(source_KVM_guests=int(next(r['source_KVM_guests']for r in ledger if r['kind']=='source'and r['cohort']==name)),copy_parallelism=parallel,kept=keeps,trial_clock_ns=C,external_prefix_ns=prefix,authoring_prefix_ns=prep.get('current_authoring_build_prefix_ns',0),prior_failed_preparation_ns=prep.get('prior_failed_preparation_ns',0),observed_execution_span_ns=C+prefix,shared_preparation_ns=prep['ns'],calibration_wall_sum_ns=cal,decision_wall_sum_ns=dec,future_wall_sum_ns=future,reference_timed_sum_ns=R,selected_timed_sum_ns=S,native_audit_timed_sum_ns=N,timed_interval_sum_ns=R+S+N,trial_balance_available=int(avail),sequential_interval_accounting=int(parallel==1),historical_charge_ns=p['historical_charge_ns'],new_savings_credit_ns=0))
  if parallel==1:
   sequential+=1;remainder=C+prefix-prep['ns']-cal-dec-future;assert remainder>=0 and C+prefix>=R+S+N;check(row,dict(outside_episode_intervals_ns=remainder,outside_timed_future_ns=C+prefix-R-S-N))
   if keeps>0:retained+=1;positive+=2*R+N>=C+prefix
   if keeps==2:check(row,dict(sum_episode_balances_ns=sum(observed_nets),trial_minus_episode_sum_ns=prep['ns']-remainder));assert 2*R+N-C-prefix==sum(observed_nets)+prep['ns']-remainder
   else:assert row['sum_episode_balances_ns']==row['trial_minus_episode_sum_ns']==''
  else:assert row['outside_episode_intervals_ns']==row['outside_timed_future_ns']==row['sum_episode_balances_ns']==row['trial_minus_episode_sum_ns']=='';fields_unknown+=4
  if avail:
   available+=1;including=R-(C+prefix);excluding=including+R+N;check(row,dict(diagnostics_included_trial_balance_ns=including,diagnostics_excluded_trial_balance_ns=excluding,audits_and_partial_history_balance_ns=including-p['historical_charge_ns']));all_in_positive+=including>=0
  else:
   for key in ['diagnostics_included_trial_balance_ns','diagnostics_excluded_trial_balance_ns','audits_and_partial_history_balance_ns']:assert row[key]=='';fields_unknown+=1
 counts={r['metric']:r['value']for r in rows if r['kind']=='count'};check(counts,dict(source_cohorts=len(trials),sequential_trials=sequential,sequential_kept_trials=retained,sequential_kept_nonnegative=positive,available_trial_balances=available,unavailable_concurrent_kept_trials=len(trials)-available,diagnostics_included_nonnegative=all_in_positive,source_KVM_guests=sum(int(r['source_KVM_guests'])for r in ledger if r['kind']=='source'),new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0))
 proof=dict(independent_numeric_fields=numeric,source_snapshot_payloads_equal=snapshots,unknown_fields_preserved=fields_unknown,source_cohorts=len(trials),sequential_trials=sequential,sequential_kept_trials=retained,sequential_kept_nonnegative=positive,available_trial_balances=available,diagnostics_included_nonnegative=all_in_positive,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0);(raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path,default=HERE/'results.csv');a=p.parse_args();audit(a.raw.absolute(),a.report)
