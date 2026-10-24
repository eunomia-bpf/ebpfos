#!/usr/bin/env python3
"""Keep projected decisions, observed costs and unknown futures separate."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,destination=None):
 dest=destination or HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');rows=[];episodes=[];guests=outputs=boundaries=jobs=windows=0
 for source in plan['sources']:
  name=source['cohort'];base=raw/name;width=source['jobs_per_timed_window'];field='job_ns'if width==1 else'batch_ns';prior=table(base/'report.csv.gz');source_plan=record(base/'source-plan.json.gz');horizon=source_plan['future_jobs'];history=source_plan['historical_charge_ns'];state=record(base/'state.json.gz');assert state['complete']and horizon%width==0
  counts={r['metric']:int(r['value'])for r in prior if r['kind']=='proposal_count'};guests+=state['KVM_boots'];outputs+=counts['checked_Git_jobs'];boundaries+=counts['CRC_boundaries']
  rows.append(dict(kind='source',cohort=name,source=source['source_run'],jobs_per_timed_window=width,declared_future_jobs=horizon,timing_field=field,source_KVM_guests=state['KVM_boots'],source_Git_outputs=counts['checked_Git_jobs'],source_CRC_boundaries=counts['CRC_boundaries']))
  for copy in [1,2]:
   ep=base/f'copy-{copy}';d=table(ep/'decision.csv.gz')[0];cost=record(ep/'costs.json.gz');cal=table(ep/'calibration.csv.gz');idx={(r['role'],r['phase'],int(r['block'])):r for r in cal};assert len(cal)==len(idx)==160
   prices={p:sorted(int(idx['calibration',p,b]['job_ns'])for b in range(32))[16]for p in ['base','unchanged','proposal']};wins={p:sum(100*int(idx['calibration','proposal',b]['job_ns'])<=95*int(idx['calibration',p,b]['job_ns'])for b in range(32))for p in ['base','unchanged']};performance=int(100*prices['proposal']<=95*min(prices['base'],prices['unchanged'])and min(wins.values())>=24)
   credit=horizon*max(0,min(prices['base'],prices['unchanged'])-prices['proposal']);fee=int(d['reuse_fee_used_ns']);allowance=int(d.get('rollout_allowance_ns',0));qualification_fee=int(d.get('qualification_fee_used_ns',fee));assert fee==qualification_fee+allowance
   keep=int(d['keep_reuse']);shadow=int(performance and credit>=qualification_fee);assert keep==int(performance and credit>=fee)and credit==int(d['credit_ns'])and horizon==int(d['future_jobs'])and performance==int(d['performance'])
   if 'keep_without_rollout_allowance'in d:assert shadow==int(d['keep_without_rollout_allowance'])
   qual=sum(cost[k]for k in ['shared_preparation_ns','calibration_wall_ns','decision_wall_ns']);assert qual==cost['qualification_actual_ns']
   item=dict(kind='episode',cohort=name,copy=copy,jobs_per_timed_window=width,declared_future_jobs=horizon,performance=performance,keep=keep,history_keep=int(d['keep_history']),qualification_only_shadow_keep=shadow,changed_by_rollout_allowance=int(shadow!=keep),future_observed=bool(keep),executed_future_jobs=horizon*keep,matched_timing_windows=(horizon//width)*keep,original_median_ns_per_job=prices['base'],unchanged_median_ns_per_job=prices['unchanged'],proposal_median_ns_per_job=prices['proposal'],original_wins=wins['base'],unchanged_wins=wins['unchanged'],projected_credit_ns=credit,qualification_fee_ns=qualification_fee,rollout_allowance_ns=allowance,decision_fee_ns=fee,predicted_margin_ns=credit-fee,qualification_actual_ns=qual,observed_qualification_spend_ns=qual,historical_charge_ns=history,classification='rejected; future unobserved')
   original=next(r for r in prior if r['kind']=='qualification_decision'and r['copy']==str(copy));assert int(original['qualification_actual_ns'])==qual
   if keep:
    future=table(ep/'future.csv.gz');pairs={(r['role'],int(r['block'])):int(r[field])for r in future if r['role']in ['reference','selected']};n=horizon//width;assert len(pairs)==2*n
    ref=sum(pairs['reference',b]for b in range(n));selected=sum(pairs['selected',b]for b in range(n));oracles=[r for r in future if r['role']=='oracle'];assert len(oracles)==2*(n//16)and len(future)==2*n+len(oracles)
    native=sum(int(r[field])for r in oracles);saving=ref-selected;overhead=cost['future_wall_ns']-ref-selected-native;assert overhead>=0;net=saving-qual-overhead
    terms=dict(savings_prediction_error_ns=credit-saving,qualification_fee_error_ns=qual-qualification_fee,rollout_allowance_error_ns=overhead-allowance);gap=credit-fee-net;assert gap==sum(terms.values())
    item.update(realized_savings_ns=saving,future_reference_ns=ref,future_selected_ns=selected,observed_rollout_overhead_ns=overhead,observed_bounded_net_ns=net,observed_audit_ns=ref+native,audit_inclusive_net_ns=net-ref-native,audit_and_history_net_ns=net-ref-native-history,future_beneficial=net>=0,predicted_minus_observed_margin_ns=gap,dominant_absolute_error_component=max(terms,key=lambda k:abs(terms[k])),classification='observed bounded gain'if net>=0 else'observed bounded loss',**terms)
    for key,value in dict(realized_savings_ns=saving,future_overhead_ns=overhead,accounted_reuse_net_ns=net).items():assert int(original[key])==value
    ledger=next(r for r in prior if r['kind']=='observed_audit_ledger'and r['copy']==str(copy));assert int(ledger['balance_after_observed_audits_ns'])==net-ref-native and int(ledger['balance_after_audits_and_history_ns'])==net-ref-native-history
    jobs+=horizon;windows+=n
   else:assert not(ep/'future.csv.gz').exists()and cost['future_skipped']and cost['future_wall_ns']==0
   episodes.append(item);rows.append(item)
 kept=[r for r in episodes if r['keep']];positive=sum(r['observed_bounded_net_ns']>=0 for r in kept)
 counts=dict(cohorts=len(plan['sources']),episodes=len(episodes),kept_future_observed=len(kept),bounded_nonnegative=positive,bounded_negative=len(kept)-positive,rejected_future_unobserved=len(episodes)-len(kept),audit_inclusive_nonnegative=sum(r['audit_inclusive_net_ns']>=0 for r in kept),history_inclusive_nonnegative=sum(r['audit_and_history_net_ns']>=0 for r in kept),changed_cost_decisions=sum(r['changed_by_rollout_allowance']for r in episodes),source_KVM_guests=guests,source_checked_Git_jobs=outputs,source_CRC_boundaries=boundaries,matched_timing_windows=windows,executed_future_jobs=jobs,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0,avoided_loss_credit_ns=0)
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in counts.items())
 latest=[r for r in episodes if r['cohort']=='eight-priced'];priced_detail=f'The latest eight-caller priced trial uses sequential episodes and a{max(r["rollout_allowance_ns"]for r in latest)/1e9:.3f}s prior-rollout allowance. 'if latest else''
 text=f'{len(plan["sources"])} completed CRC cohorts retain {len(episodes)} actual decisions: {len(kept)} observed kept futures, {positive} nonnegative bounded episode balances and {counts["rejected_future_unobserved"]} rejected futures with unknown outcomes. CSV reconstructs calibration, declared job horizons, qualification/rollout costs and signed forecast errors; unobserved savings and balances stay blank. {priced_detail}Parallelism and shared-host conditions differ across cohorts,so these rows do not isolate a pricing-policy effect. All kept episodes remain negative after measured audits and partial history; shared preparation and overlapping histories are not summed. The separate concurrent retry and interrupted attempt are excluded; interrupted future cost remains unknown with zero future credit. No new execution,decision or savings credit; planning/harness/reporting/billing remain unpriced. Sources:{guests} KVM guests/{outputs:,} exact Git outputs/{boundaries:,} CRC boundaries. Generic verifier extensions/cap2,048 versus upstream256; full agent net and whole compiled-kernel overhead remain unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/`.\n'
 assert counts['audit_inclusive_nonnegative']==counts['history_inclusive_nonnegative']==0
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for label,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/label).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
