#!/usr/bin/env python3
"""Keep rollout-priced decisions distinct from unobserved futures."""
import argparse,collections,csv,gzip,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,destination=None):
 location=str(raw.relative_to(ROOT))if raw.is_relative_to(ROOT)else str(raw)
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');facts=record(raw/'pack-fixtures.json.gz')if(raw/'pack-fixtures.json.gz').exists()else{};rows=[];decisions=[];checked=boundaries=requests=owners_seen=proposal_future=0
 case='uniform-large';mix=plan['mix_slots'];prior_rows=table(raw/'prior-report.csv.gz');observed=[r for r in prior_rows if r['kind']=='qualification_decision'and int(r['future_selected_jobs'])>0];allowance=max((int(r['future_overhead_ns'])for r in observed),default=0);horizon=int(plan['future_jobs']);future_count=int(plan['future_batches']);audits=(future_count+15)//16;future_rows=2*future_count+2*audits
 for copy in [1,2]:
  episode=raw/f'{case}-{copy}';cal=raw/f'{case}-calibration-{copy}'
  if not(episode/'decision.csv.gz').exists():continue
  decision=table(episode/'decision.csv.gz')[0]
  if not(episode/'costs.json.gz').exists():
   if state['complete']:raise ValueError('completed episode has no cost ledger')
   rows.append(dict(kind='pending_qualification',copy=copy,**decision));continue
  cost=record(episode/'costs.json.gz');batches=table(cal/'batches.csv.gz');jobs=table(cal/'jobs.csv.gz');indexed={(b['role'],b['phase'],int(b['block'])):b for b in batches}
  if len(batches)!=160 or len(indexed)!=160 or len(jobs)!=2560:raise ValueError('calibration population differs')
  groups={p:[int(indexed['calibration',p,b]['job_ns'])for b in range(32)]for p in ['base','unchanged','proposal']};a,b,c=[sorted(groups[p])[16]for p in groups];wins=[sum(groups['proposal'][i]*100<=groups[p][i]*95 for i in range(32))for p in ['base','unchanged']];performance=int(c*100<=min(a,b)*95 and min(wins)>=24);credit=max(0,min(a,b)-c)*horizon;keep=int(performance and credit>=int(decision['reuse_fee_used_ns']));history_keep=int(performance and credit>=int(decision['history_fee_used_ns']))
  unpriced_keep=int(performance and credit>=int(decision['qualification_fee_used_ns']));expected=dict(keep_without_rollout_allowance=unpriced_keep,rollout_allowance_ns=allowance,prior_rollout_episodes=len(observed),keep_reuse=keep,keep_history=history_keep,performance=performance,original_wins=wins[0],unchanged_wins=wins[1],original_ns=a,unchanged_ns=b,proposal_ns=c,credit_ns=credit,future_jobs=horizon)
  if int(decision['reuse_fee_used_ns'])!=int(decision['qualification_fee_used_ns'])+allowance or int(decision['history_fee_used_ns'])!=int(decision['reuse_fee_used_ns'])+plan['historical_charge_ns']:raise ValueError('rollout-priced fee differs')
  if any(int(decision[k])!=v for k,v in expected.items()):raise ValueError('fixed job-budget selection differs')
  if cost['qualification_actual_ns']!=sum(cost[k]for k in ['shared_preparation_ns','calibration_wall_ns','decision_wall_ns']):raise ValueError('qualification accounting differs')
  future=raw/f'{case}-future-{copy}';saving=overhead=future_reference_ns=future_selected_ns=0;native_ratio=zlib_ratio='';future_jobs=future_batches=[]
  if keep:
   future_jobs=table(future/'jobs.csv.gz');future_batches=table(future/'batches.csv.gz');pairs={(b['role'],int(b['block'])):int(b['batch_ns'])for b in future_batches if b['role']in ['reference','selected']};audit={(b['phase'],int(b['block'])):int(b['batch_ns'])for b in future_batches if b['role']=='oracle'}
   if len(future_jobs)!=16*future_rows or len(future_batches)!=future_rows or len(pairs)!=2*future_count or len(audit)!=2*audits:raise ValueError('predeclared future population differs')
   saving=sum(pairs['reference',i]-pairs['selected',i]for i in range(future_count));future_reference_ns=sum(pairs['reference',i]for i in range(future_count));future_selected_ns=sum(pairs['selected',i]for i in range(future_count));overhead=cost['future_wall_ns']-sum(int(b['batch_ns'])for b in future_batches)
   if overhead<0:raise ValueError('rollout wall below measured batches')
   native_ratio=statistics.median(pairs['selected',i]/audit['base',i]for i in range(0,future_count,16));zlib_ratio=statistics.median(pairs['selected',i]/audit['builtin',i]for i in range(0,future_count,16));audit_ns=sum(pairs['reference',i]for i in range(future_count))+sum(audit.values());net=saving-cost['qualification_actual_ns']-overhead;rows.append(dict(kind='observed_audit_ledger',copy=copy,audit_job_ns=audit_ns,balance_after_observed_audits_ns=net-audit_ns,balance_after_audits_and_history_ns=net-audit_ns-plan['historical_charge_ns']));proposal_future+=horizon
  elif future.exists()or not cost['future_skipped']or cost['future_wall_ns']:raise ValueError('rejection ran future work')
  item=dict(kind='qualification_decision',copy=copy,performance=performance,reuse_keep=keep,history_keep=history_keep,keep_without_rollout_allowance=unpriced_keep,rollout_allowance_ns=allowance,qualification_fee_used_ns=decision['qualification_fee_used_ns'],original_wins=wins[0],unchanged_wins=wins[1],gain_percent=100*(1-c/a),unchanged_gain_percent=100*(1-c/b),original_median_ns_per_job=a,unchanged_median_ns_per_job=b,proposal_median_ns_per_job=c,projected_credit_ns=credit,decision_reuse_fee_ns=decision['reuse_fee_used_ns'],decision_history_fee_ns=decision['history_fee_used_ns'],qualification_actual_ns=cost['qualification_actual_ns'],future_selected_jobs=horizon if keep else 0,future_selected_batches=future_count if keep else 0,realized_savings_ns=saving,future_reference_ns=future_reference_ns,future_selected_ns=future_selected_ns,future_gain_percent=100*saving/future_reference_ns if keep else'',future_overhead_ns=overhead,accounted_reuse_net_ns=saving-cost['qualification_actual_ns']-overhead,future_ratio_native=native_ratio,future_ratio_zlib=zlib_ratio);decisions.append(item);rows.append(item)
  if keep:
   projected_net=credit-int(decision['reuse_fee_used_ns']);saving_error=credit-saving;fee_error=cost['qualification_actual_ns']-int(decision['qualification_fee_used_ns']);observed_net=saving-cost['qualification_actual_ns']-overhead
   rows.append(dict(kind='prediction_error',copy=copy,projected_net_ns=projected_net,prediction_minus_observed_ns=projected_net-observed_net,savings_prediction_error_ns=saving_error,qualification_fee_error_ns=fee_error,rollout_overhead_ns=overhead,rollout_forecast_error_ns=overhead-allowance))
  for phase in ['base','unchanged','proposal']:
   for native in ['base','builtin']:rows.append(dict(kind='calibration_native_ratio',copy=copy,arm=phase,native='native-source'if native=='base'else'native-zlib',ratio=statistics.median(int(indexed['calibration',phase,i]['batch_ns'])/int(indexed['oracle',native,i]['batch_ns'])for i in range(32)),paired_batches=32,paired_jobs=512,workers=16,method='median of32 paired sixteen-job batch ratios;eight vCPUs;calibration only'))
  for stage,guest,items,timings in [('calibration',cal,jobs,batches)]+([('future',future,future_jobs,future_batches)]if keep else[]):
   if table(guest/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]or table(guest/'capacity.csv.gz')!=[dict(online_cpus='8',callers='16')]or gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()!=b'0':raise ValueError('failed guest/clock/capacity')
   owners=table(guest/'owners.csv.gz');phases=['base','unchanged','proposal']if stage=='calibration'else['base','proposal'];expected_owners={(str(w),p,str(w%8))for w in range(16)for p in phases}
   if len(owners)!=len(expected_owners)or len({o['map_id']for o in owners})!=len(owners)or{(o['worker'],o['phase'],o['cpu'])for o in owners}!=expected_owners:raise ValueError('shared CRC owners or CPU placement differs')
   owners_seen+=len(owners);rows.extend(dict(kind='worker_owner',stage=stage,copy=copy,**o)for o in owners)
   for owner in owners:
    checks=table(guest/('checks-'+owner['phase']+'-'+owner['worker']+'.csv.gz'));expected_checks=40 if owner['phase']=='base'else 80
    if len(checks)!=expected_checks or any(c['expected']!=c['result']or int(c['version'])!=(3 if c['phase']=='proposal'else 2 if c['phase']=='unchanged'else 1)for c in checks):raise ValueError('CRC boundary mismatch')
    boundaries+=len(checks)
   grouped=collections.defaultdict(list)
   for j in items:
    pack=mix[(int(j['block'])+int(j['worker']))%4]
    if j['pack']!=pack or j['hash']!=facts[pack]['expected_hash']or int(j['index_bytes'])!=facts[pack]['index_bytes']or j['index_match']!='1'or int(j['compiled'])!=int(j['role']!='oracle')or int(j['version'])!=(3 if j['phase']=='proposal'else 2 if j['phase']=='unchanged'else 1):raise ValueError('actual Git output/provider differs')
    grouped[j['role'],j['phase'],j['block']].append(j);requests+=int(j['commands'])*int(j['compiled'])
   if len(grouped)!=len(timings):raise ValueError('missing/duplicate batch')
   for b in timings:
    group=grouped[b['role'],b['phase'],b['block']]
    if len(group)!=16 or{int(j['worker'])for j in group}!=set(range(16))or int(b['jobs'])!=16 or int(b['job_ns'])!=int(b['batch_ns'])//16 or collections.Counter(j['pack']for j in group)!=collections.Counter(mix*4):raise ValueError('decision job units or pack population differs')
   checked+=len(items)
   for role,phase in sorted({(b['role'],b['phase'])for b in timings}):
    values=[int(b['batch_ns'])for b in timings if(b['role'],b['phase'])==(role,phase)];rows.append(dict(kind='batch_price',copy=copy,stage=stage,role=role,phase=phase,batches=len(values),jobs=16*len(values),mean_batch_ns=sum(values)/len(values),median_batch_ns=statistics.median(values),mean_ns_per_job=sum(values)/(16*len(values)),scope='aggregate fork/exec/release/wait makespan divided by16;not individual latency or isolated call cost'))
 counts=dict(actual_KVM_attempts=state['KVM_boots'],checked_Git_jobs=checked,CRC_boundaries=boundaries,private_owners=owners_seen,compiled_requests=requests,proposal_calibration_jobs=512*len(decisions),proposal_future_jobs=proposal_future,agent_decisions=sum((raw/f'{case}-{copy}/decision.csv.gz').exists()for copy in [1,2]),new_candidate_proposals=0,prior_observed_rollout_episodes=len(observed));rows.extend(dict(kind='proposal_count',metric=k,value=v)for k,v in counts.items());rows.extend(dict(kind='protocol',metric=k,value=v)for k,v in plan.items())
 if state['complete']and(len(decisions)!=2 or state['KVM_boots']!=2+sum(r['reuse_keep']for r in decisions)or checked!=5120+16*future_rows*sum(r['reuse_keep']for r in decisions)or boundaries!=6400+1920*sum(r['reuse_keep']for r in decisions)):raise ValueError('complete population differs')
 def span(key,scale=1,fmt='.2f',population=decisions):
  v=[float(r[key])/scale for r in population];return format(min(v),fmt)+'–'+format(max(v),fmt)
 outcome='Incomplete: '+' '.join(state.get('error',state['phase']).split())+'. '
 if state['complete']:outcome=f'Calibration gains {span("gain_percent")}% against original compiled CRC; timing passes {sum(r["performance"]for r in decisions)}/2 and cost keeps {sum(r["reuse_keep"]for r in decisions)}/2. Projected credit {span("projected_credit_ns",1e9)}s versus {span("decision_reuse_fee_ns",1e9)}s fees; realized future savings {span("realized_savings_ns",1e9)}s and bounded episode net {span("accounted_reuse_net_ns",1e9)}s. '
 kept=[r for r in decisions if r['reuse_keep']]
 if kept:outcome+=f'Actual future time falls {span("future_gain_percent",population=kept)}% versus original compiled CRC. Selected future batch cost {span("future_ratio_native",fmt=".3f",population=kept)}x native source CRC/{span("future_ratio_zlib",fmt=".3f",population=kept)}x zlib. '
 if state['complete']:
  outcome=f'Rollout-priced CRC reuse at sixteen callers: the C++ selector keeps {sum(r["reuse_keep"]for r in decisions)}/2 episodes versus {sum(r["keep_without_rollout_allowance"]for r in decisions)}/2 under its qualification-only fee on the same new calibration rows; timing passes {sum(r["performance"]for r in decisions)}/2. The {allowance/1e9:.3f}s allowance is the maximum of {len(observed)} prior observed rollouts,declared before this run; it is an estimate,not a bound. '
  if kept:outcome+=f'Retained future savings are {span("realized_savings_ns",1e9,population=kept)}s and bounded net {span("accounted_reuse_net_ns",1e9,population=kept)}s; selected future batch ratios are {span("future_ratio_native",fmt=".3f",population=kept)}x native source CRC/{span("future_ratio_zlib",fmt=".3f",population=kept)}x zlib. '
  rejected=[r for r in decisions if not r['reuse_keep']]
  if rejected:outcome+=f'{len(rejected)} rejected episodes spend {span("qualification_actual_ns",1e9,population=rejected)}s each on qualification; their futures remain unobserved,no avoided-loss credit. '
 text=outcome+f'{state["KVM_boots"]} KVM guests check {checked:,} Git outputs/{boundaries:,} CRC boundaries with {owners_seen} private owners and {proposal_future:,} selected future jobs. Same16MiB pack,compiled objects,controller,5%/24-of-32 timing rule and16,384-job horizon; only the cost fee changes. Two concurrent copies each run16 callers on8 guest CPUs,shared16-core host. Each charges full shared preparation and its measured qualification/rollout overhead; episodes are not additive. Historical ledger {plan["historical_charge_ns"]/1e9:,.1f}s adds the prior study recorded execution prefix once,before final archival/report/audit; reference/native audit time stays separate. New policy authoring/planning,harness/reporting/billing remain unpriced; bounded net is not full agent net. HPET;generic verifier extensions/cap2,048 versus upstream256;whole compiled-kernel overhead unmeasured. [CSV](results.csv);raw `{location}/`.\n'


 if not state['complete']:
  detail=' '
  for d in decisions:
   if d['reuse_keep']:detail+=f'Copy {d["copy"]} completed {d["future_selected_jobs"]:,} selected jobs: {d["realized_savings_ns"]/1e9:.2f}s savings and {d["accounted_reuse_net_ns"]/1e9:.2f}s bounded net after qualification/rollout costs; future batches cost {d["future_ratio_native"]:.3f}x native source CRC/{d["future_ratio_zlib"]:.3f}x zlib. '
  text=f'Rollout-priced CRC evaluation is incomplete: {state.get("error",state["phase"])} across {state["KVM_boots"]} KVM attempts. '+detail+f'The 16,384-job horizon was declared before timing; pack,controller and compiled objects are retained;the C++ fee estimator changes. Final two-copy benefit remains pending; audit/history balances remain separate and harness/reporting/billing unpriced. [CSV](results.csv); raw `{location}/`.\n'

 if(raw/'inactive-report-storage.json.gz').exists():
  storage=record(raw/'inactive-report-storage.json.gz')
  rows.extend(dict(kind='storage',metric=k,value=storage[k])for k in ['scope','files','bytes','workspace_free_before','workspace_free_before_second_pass','workspace_free_after','backings_retained','timing_scope'])
 for metric,value in dict(prior_rollout_allowance_ns=allowance if observed else'',prior_observed_rollout_episodes=len(observed),prior_historical_charge_ns=plan['prior_historical_charge_ns'],prior_measurement_execution_prefix_ns=plan['prior_measurement_execution_prefix_ns']).items():rows.append(dict(kind='cost_source',metric=metric,value=value))
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
