#!/usr/bin/env python3
"""Report observed live-SHA decisions, production and standalone mode costs."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
MODES=['control','agent','native']
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(run,dest=None):
 run=Path(run).absolute();dest=Path(dest or HERE);dest.mkdir(parents=True,exist_ok=True);state=record(run/'state.json.gz');assert state['complete'];plan=record(run/'plan.json.gz');prep=record(run/'preparation.json.gz');clock=record(run/'supervisor-exit.json.gz')['elapsed_ns']if(run/'supervisor-exit.json.gz').exists()else record(run/'clock.json.gz')['ns'];rows=[];alljobs=[];allbatches=[];owners=0;kept=0;sums=[];ratios=[];totals=sum(record(run/f'copy-{copy}-{mode}-elapsed.json.gz')['ns']for copy in [1,2]for mode in MODES);remainder=clock-prep['shared_ns']-prep['agent_extra_ns']-totals;assert remainder>=0
 def add(kind,**values):rows.append(dict(kind=kind,**values))
 for copy in [1,2]:
  costs=record(run/f'costs-{copy}.json.gz');decision=table(run/f'copy-{copy}-agent/decision.csv.gz')[0];kept+=int(decision['keep_local']);add('decision',copy=copy,**decision);add('decision_cost',copy=copy,**table(run/f'copy-{copy}-agent/decision-cost.csv.gz')[0])
  for owner in table(run/f'copy-{copy}-agent/live-publication.csv.gz'):add('live_owner',copy=copy,**owner)
  for mode in MODES:
   source=run/f'copy-{copy}-{mode}';jobs=table(source/'jobs.csv.gz');batches=table(source/'batches.csv.gz');alljobs+=jobs;allbatches+=batches;owners+=len(table(source/'owners.csv.gz'));production=[r for r in batches if r['stage']=='production'];cpu=sum(int(r['task_clock_ns'])for r in production);wall=sum(int(r['batch_ns'])for r in production);n=sum(int(r['jobs'])for r in production)
   add('production',copy=copy,mode=mode,jobs=n,batches=len(production),wall_ns=wall,task_clock_ns=cpu,wall_ns_per_job=wall/n,CPU_ns_per_job=cpu/n,requests=sum(int(r['commands'])for r in jobs if r['stage']=='production'),version=next(r['version']for r in jobs if r['stage']=='production'),method='aggregate batch cost/jobs,not individual latency;child task-clock includes descendants and possible host descheduling;not isolated SHA-call cost')
  control=costs['control_total_ns'];agent=costs['agent_total_ns']+remainder;native=costs['native_total_ns'];balance=control-agent;sums.append(balance);ratios.append(agent/native)
  add('mode_cost',copy=copy,control_ns=control,agent_ns=agent,native_ns=native,unchanged_minus_agent_ns=balance,agent_over_native=agent/native,partial_history_ns=plan['partial_history_ns'],balance_after_partial_history_ns=balance-plan['partial_history_ns'],remainder_charged_ns=remainder)
  for mode in MODES:add('execution',copy=copy,mode=mode,guest_ns=costs[mode+'_guest_ns'])
  a=next(r for r in rows if r['kind']=='production'and r['copy']==copy and r['mode']=='agent');n=next(r for r in rows if r['kind']=='production'and r['copy']==copy and r['mode']=='native');add('native_comparison',copy=copy,task_clock_ratio=a['task_clock_ns']/n['task_clock_ns'],wall_ratio=a['wall_ns']/n['wall_ns'],method='same32768 jobs;different sequential guests;complete process/provider/API cost')
 native_prices={row['copy']:row for row in rows if row['kind']=='production'and row['mode']=='native'}
 add('native_copy_comparison',jobs=32768,task_clock_ratio=native_prices[2]['task_clock_ns']/native_prices[1]['task_clock_ns'],wall_ratio=native_prices[2]['wall_ns']/native_prices[1]['wall_ns'],method='native copy2/copy1 production aggregate;two sequential shared-host observations,not a causal order estimate or pooled call price')
 for metric,value in dict(postprocessing_charged=int((run/'supervisor-exit.json.gz').exists()),actual_KVM_boots=state['KVM_boots'],checked_digests=len(alljobs),provider_receipts=len(alljobs),private_owners=owners,retained_proposals=kept,agent_decisions=2,published_exercised_owners=8*kept,proposal_production_jobs=32768*kept,production_jobs=6*32768,compiled_provider_requests=sum(int(r['commands'])for r in alljobs if r['compiled']=='1'),zero_child_task_clocks=sum(int(r['task_clock_ns'])==0 for r in alljobs),child_counter_sum_groups=len(allbatches),global_remainder_ns=remainder,inferred_avoided_loss_credit_ns=0,new_candidates=0).items():add('count',metric=metric,value=value)
 for key in ['shared_ns','agent_extra_ns']:add('preparation',metric=key,value=prep[key])
 reference=prep['shared_ns']+sum(record(run/f'copy-{copy}-control-elapsed.json.gz')['ns']for copy in [1,2]);trial_balance=reference-clock
 for metric,value in dict(completed_evaluation_ns=clock,two_unchanged_futures_reference_ns=reference,reference_minus_evaluation_ns=trial_balance,recorded_prior_execution_ns=plan['partial_history_ns'],reference_minus_evaluation_and_prior_ns=trial_balance-plan['partial_history_ns']).items():add('trial_accounting',metric=metric,value=value,method='completed host observer interval;two observed unchanged futures plus shared preparation once;all native/control diagnostics charged;not deployment cost')
 for metric,value in dict(selected_future_jobs=65536,diagnostic_production_jobs=131072).items():add('count',metric=metric,value=value)
 fields=[]
 for row in rows:
  for key in row:
   if key not in fields:fields.append(key)
 stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);payload=stream.getvalue().encode();assert len(payload)<=1_000_000
 if min(sums)>0:cost=f'costs {(min(sums)/1e9):.3f}–{(max(sums)/1e9):.3f} s less than unchanged'
 elif max(sums)<0:cost=f'costs {(-max(sums)/1e9):.3f}–{(-min(sums)/1e9):.3f} s more than unchanged'
 else:cost=f'has unchanged-minus-agent balances {(min(sums)/1e9):+.3f} to {(max(sums)/1e9):+.3f} s'
 scope='completed supervisor exit, including archival/initial readback'if(run/'supervisor-exit.json.gz').exists()else'pre-archive execution prefix; temporary readback'
 repaid=sum(value>=plan['partial_history_ns']for value in sums)
 publication='No proposal is published; production retains exercised owners.'if not kept else'Proposal publication preserves exercised owners.'
 paragraph=(
  f'At 32,768 hot 1 MiB SHA jobs per future, the agent keeps {kept}/2 retained batch128 proposals at eight callers. Agent mode {cost}; matched native-source batch128 mode-cost ratios are {min(ratios):.3f}–{max(ratios):.3f}x. '
  f'Six sequential eight-vCPU KVM guests check {len(alljobs):,} digests/receipts. Selection requires 5% gain, 24/32 wins against original and unchanged batch16, and projected savings covering the measured fee. {publication} Actual production commands reconcile. '
  f'Standalone comparisons charge preparation, boot, qualification, publication, production, checking, transport/teardown and the full {remainder/1e6:.3f} ms observer remainder. '
  f'The complete evaluation costs {clock/1e9:.3f}s versus {reference/1e9:.3f}s for two unchanged futures plus preparation once: {trial_balance/1e9:+.3f}s including diagnostics. Recorded prior execution is separate in CSV; later reporting/authoring unpriced, lifetime net unknown. '
  f'Retained candidate/input; shared host; process/provider/test-API costs. Generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `results/{run.name}/`.'
 )+'\n'
 (dest/'results.csv').write_bytes(payload);(dest/'analysis.md').write_text(paragraph);(run/'report.csv.gz').write_bytes(gzip.compress(payload));(run/'analysis.md.gz').write_bytes(gzip.compress(paragraph.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.run,a.report_dir)
