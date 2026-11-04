#!/usr/bin/env python3
"""Attribute observed application savings, episode costs and unpaid audits/history."""
import argparse,csv,gzip,io,json
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');rows=[];episodes=[];checked=CRC=source_guests=matched_pairs=audit_pairs=0
 for source in plan['sources']:
  cohort=source['cohort'];base=raw/cohort;prior=table(base/'report.csv.gz');source_guests+=record(base/'state.json.gz')['KVM_boots'];checked_here=CRC_here=0
  for copy in [1,2]:
   episode=base/('copy-'+str(copy));decision=table(episode/'decision.csv.gz')[0];cost=record(episode/'costs.json.gz');keep=int(decision['keep_reuse']);cal=table(episode/'calibration/jobs.csv.gz');indexed={(j['role'],j['phase'],int(j['block'])):j for j in cal}
   if len(cal)!=160 or len(indexed)!=160:raise ValueError('calibration grid differs')
   groups={p:[int(indexed['calibration',p,i]['job_ns'])for i in range(32)]for p in ['base','unchanged','proposal']};a,b,c=[sorted(groups[p])[16]for p in groups];wins=[sum(groups['proposal'][i]*100<=groups[p][i]*95 for i in range(32))for p in ['base','unchanged']];credit=max(0,min(a,b)-c)*8192;performance=int(c*100<=min(a,b)*95 and min(wins)>=24)
   if performance!=int(decision['performance'])or keep!=int(performance and credit>=int(decision['reuse_fee_used_ns']))or credit!=int(decision['credit_ns']):raise ValueError('actual fixed decision differs')
   qual=cost['shared_preparation_ns']+cost['calibration_wall_ns']+cost['decision_wall_ns']
   if qual!=cost['qualification_actual_ns']:raise ValueError('qualification cost differs')
   future=[];savings=overhead=reference=native=selected=0;first=budget=cut=fraction='';sufficient='';last=0
   if keep:
    future=table(episode/'future/jobs.csv.gz');pairs={(j['role'],int(j['block'])):j for j in future if j['role']in ['reference','selected']};oracles=[j for j in future if j['role']=='oracle']
    if len(future)!=17408 or len(pairs)!=16384 or len(oracles)!=1024:raise ValueError('future grid differs')
    differences=[int(pairs['reference',i]['job_ns'])-int(pairs['selected',i]['job_ns'])for i in range(8192)];savings=sum(differences);reference=sum(int(j['job_ns'])for j in future if j['role']=='reference');selected=sum(int(j['job_ns'])for j in future if j['role']=='selected');native=sum(int(j['job_ns'])for j in oracles);overhead=cost['future_wall_ns']-reference-selected-native
    if overhead<0:raise ValueError('rollout wall is below job times')
    balance=-qual-overhead;prefix_savings=0
    for count,difference in enumerate(differences,1):
     prefix_savings+=difference;balance+=difference
     if balance<0:last=count
     if count in plan['prefixes']:rows.append(dict(kind='observed_prefix',cohort=cohort,copy=copy,jobs=count,realized_savings_ns=prefix_savings,upfront_qualification_and_full_rollout_overhead_ns=qual+overhead,net_ns=balance,scope='observed prefix; full observed episode overhead charged upfront; no extrapolation'))
    first=str(last+1)if last<8192 else'none_observed';budget=savings-qual;cut=max(0,qual+overhead-savings);fraction=float(F(cut,overhead));sufficient=savings>=qual;matched_pairs+=8192;audit_pairs+=1024
   elif not cost['future_skipped']or cost['future_wall_ns']or(episode/'future').exists():raise ValueError('rejection acquired future work')
   net=savings-qual-overhead;audited=net-reference-native;history=audited-source['history_charge_ns'];original=next(r for r in prior if r['kind']=='qualification_decision'and r['copy']==str(copy))
   for key,value in dict(realized_savings_ns=savings,qualification_actual_ns=qual,future_overhead_ns=overhead,accounted_reuse_net_ns=net).items():
    if int(original[key])!=value:raise ValueError('attribution differs from executed episode')
   ledger=next((r for r in prior if r['kind']=='observed_audit_ledger'and r['copy']==str(copy)),None)
   if keep and(ledger is None or int(ledger['balance_after_observed_audits_ns'])!=audited or int(ledger['balance_after_audits_and_history_ns'])!=history):raise ValueError('audit/history ledger differs')
   item=dict(kind='episode',cohort=cohort,copy=copy,performance=performance,keep=keep,horizon=8192,executed_future_jobs=8192 if keep else 0,projected_credit_ns=credit,decision_fee_ns=decision['reuse_fee_used_ns'],projected_minus_realized_ns=credit-savings if keep else'',shared_preparation_ns=cost['shared_preparation_ns'],calibration_wall_ns=cost['calibration_wall_ns'],decision_wall_ns=cost['decision_wall_ns'],qualification_actual_ns=qual,future_selected_ns=selected,future_reference_ns=reference,future_native_audit_ns=native,future_overhead_ns=overhead,realized_savings_ns=savings,bounded_net_ns=net,audit_inclusive_net_ns=audited,history_charge_ns=source['history_charge_ns'],audit_and_history_net_ns=history,maximum_rollout_overhead_for_observed_savings_ns=budget,minimum_overhead_cut_for_break_even_ns=cut,required_fraction_of_observed_rollout_overhead=fraction,overhead_elimination_sufficient=sufficient,first_prefix_nonnegative_through_observed_horizon=first,bounded_nonnegative=net>=0,audit_inclusive_nonnegative=audited>=0,history_inclusive_nonnegative=history>=0);episodes.append(item);rows.append(item)
   for stage,jobs in [('calibration',cal)]+([('future',future)]if keep else[]):
    guest=episode/stage;checks=table(guest/'checks.csv.gz')
    if gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()!=b'0'or table(guest/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]or len(checks)!=120 or any(j['expected']!=j['result']for j in checks):raise ValueError('guest/clock/CRC failure')
    if any(j['index_match']!='1'for j in jobs):raise ValueError('Git output failure')
    checked_here+=len(jobs);CRC_here+=len(checks)
  prior_counts={r['metric']:int(r['value'])for r in prior if r['kind']=='proposal_count'}
  if checked_here!=prior_counts['checked_Git_jobs']or CRC_here!=prior_counts['CRC_boundaries']:raise ValueError('source population differs')
  checked+=checked_here;CRC+=CRC_here
 for source in plan['sources']:
  group=[r for r in episodes if r['cohort']==source['cohort']];kept=[r for r in group if r['keep']];summary=dict(kind='cohort',cohort=source['cohort'],copies=len(group),keeps=len(kept),bounded_nonnegative_copies=sum(r['bounded_nonnegative']for r in group),audit_inclusive_nonnegative_copies=sum(r['audit_inclusive_nonnegative']for r in group),history_inclusive_nonnegative_copies=sum(r['history_inclusive_nonnegative']for r in group))
  for key in ['qualification_actual_ns','realized_savings_ns','future_overhead_ns','bounded_net_ns','audit_inclusive_net_ns','audit_and_history_net_ns']:
   summary[key+'_min']=min(r[key]for r in group);summary[key+'_max']=max(r[key]for r in group)
  if kept:
   for key in ['required_fraction_of_observed_rollout_overhead','maximum_rollout_overhead_for_observed_savings_ns']:
    summary[key+'_min']=min(r[key]for r in kept);summary[key+'_max']=max(r[key]for r in kept)
  rows.append(summary)
 counts=dict(cohorts=len(plan['sources']),episodes=len(episodes),retained_episodes=sum(r['keep']for r in episodes),rejected_episodes=sum(not r['keep']for r in episodes),bounded_nonnegative_episodes=sum(r['bounded_nonnegative']for r in episodes),audit_inclusive_nonnegative_episodes=sum(r['audit_inclusive_nonnegative']for r in episodes),history_inclusive_nonnegative_episodes=sum(r['history_inclusive_nonnegative']for r in episodes),source_KVM_guests=source_guests,source_checked_Git_jobs=checked,source_CRC_boundaries=CRC,observed_future_pairs=matched_pairs,native_audit_pairs=audit_pairs,new_KVM_boots=0,new_agent_credit_ns=0);rows.extend(dict(kind='count',metric=k,value=v)for k,v in counts.items())
 mixed=[r for r in episodes if r['cohort']=='retained-mixed'];cuts=[100*r['required_fraction_of_observed_rollout_overhead']for r in mixed];delta=[r for r in episodes if r['cohort']=='fresh-delta-transfer']
 text=f'Across five completed CRC reuse cohorts, the unchanged rule retained {counts["retained_episodes"]}/10 episodes; only the four uniform-pack episodes recovered measured qualification and rollout costs within 8,192 future jobs. Fresh delta-transfer and retained mixed episodes saved application time but finished below zero; matched delta qualification rejected both copies and ran no future jobs. On the observed mixed traces, breaking even would require {min(cuts):.1f}–{max(cuts):.1f}% less measured rollout overhead at the same savings and qualification cost; delta-transfer savings already fall below qualification cost before any rollout overhead. This is an arithmetic cost budget, not an executed optimization or a forecast beyond the trace. CSV separates cohorts/copies, observed prefix balances, counterfactual/native audit time and historical authoring; none repays all measured audits/history, and harness/reporting/billing remain unpriced. Derivation reuses {source_guests} KVM guests/{checked:,} exact Git outputs/{CRC} CRC boundaries, with no new execution or credit. Shared host, HPET, generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
