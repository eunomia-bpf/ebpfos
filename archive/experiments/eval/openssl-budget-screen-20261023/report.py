#!/usr/bin/env python3
"""Compare a measured budget-screen policy with full qualification, charging costs."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
MODES=['full','screen']
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,dest=None):
 raw=Path(raw).absolute();dest=Path(dest or HERE);dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');assert state['complete'];plan=record(raw/'plan.json.gz');prep=record(raw/'preparation.json.gz');charged=(raw/'supervisor-exit.json.gz').exists();clock=record(raw/'supervisor-exit.json.gz')['elapsed_ns']if charged else record(raw/'clock.json.gz')['ns'];elapsed=sum(record(raw/f'copy-{c}-{m}-elapsed.json.gz')['ns']for c in[1,2]for m in MODES);remainder=clock-prep['shared_ns']-prep['screen_extra_ns']-elapsed;assert remainder>=0
 rows=[];jobs_total=groups_total=requests=zeros=0;keeps={m:0 for m in MODES};screened=advanced=0;balances=[]
 def add(kind,**values):rows.append(dict(kind=kind,**values))
 for copy in[1,2]:
  costs=record(raw/f'costs-{copy}.json.gz')
  for mode in MODES:
   guest=raw/f'copy-{copy}-{mode}';outcome=table(guest/'outcome.csv.gz')[0];add('outcome',copy=copy,mode=mode,**outcome);keeps[mode]+=int(outcome['keep']);screened+=int(outcome['screened_out']);advanced+=int(mode=='screen'and outcome['full_decision_available']=='1')
   if(guest/'screen.csv.gz').exists():add('pilot',copy=copy,mode=mode,**table(guest/'screen.csv.gz')[0])
   if(guest/'decision.csv.gz').exists():add('decision',copy=copy,mode=mode,**table(guest/'decision.csv.gz')[0])
   add('qualification',copy=copy,mode=mode,**table(guest/'decision-cost.csv.gz')[0])
   for owner in table(guest/'live-publication.csv.gz'):add('live_owner',copy=copy,mode=mode,**owner)
   jobs=table(guest/'jobs.csv.gz');batches=table(guest/'batches.csv.gz');jobs_total+=len(jobs);groups_total+=len(batches);requests+=sum(int(r['commands'])for r in jobs);zeros+=sum(int(r['task_clock_ns'])==0 for r in jobs)
   production=[r for r in batches if r['stage']=='production'];n=sum(int(r['jobs'])for r in production);wall=sum(int(r['batch_ns'])for r in production);cpu=sum(int(r['task_clock_ns'])for r in production)
   add('production',copy=copy,mode=mode,jobs=n,batches=len(production),wall_ns=wall,task_clock_ns=cpu,wall_ns_per_job=wall/n,CPU_ns_per_job=cpu/n,requests=sum(int(r['commands'])for r in jobs if r['stage']=='production'),version=3 if int(outcome['keep'])else 1,method='same production horizon;aggregate throughput cost,not individual latency;process/provider/test-API work')
   add('execution',copy=copy,mode=mode,guest_ns=costs[mode+'_guest_ns'])
  full=costs['full_total_ns'];screen=costs['screen_total_ns']+remainder;balance=full-screen;balances.append(balance)
  add('mode_cost',copy=copy,full_ns=full,screen_ns=screen,full_minus_screen_ns=balance,screen_over_full=screen/full,screen_extra_preparation_ns=prep['screen_extra_ns'],remainder_charged_ns=remainder,method='standalone paired policies;entire observer remainder and screen-only compilation charged to screen;shared preparation each mode,balances not additive')
 reference=prep['shared_ns']+sum(record(raw/f'copy-{c}-full-elapsed.json.gz')['ns']for c in[1,2])
 for metric,value in dict(completed_evaluation_ns=clock,two_full_agent_futures_reference_ns=reference,reference_minus_evaluation_ns=reference-clock).items():add('trial_accounting',metric=metric,value=value,method='all four guests and initial archive/readback charged;shared reference preparation once;earlier studies and authoring/billing unpriced')
 facts=dict(postprocessing_charged=int(charged),actual_KVM_boots=state['KVM_boots'],checked_digests=jobs_total,provider_receipts=jobs_total,private_owners=192,screen_rejections=screened,screen_advances=advanced,full_keeps=keeps['full'],screen_keeps=keeps['screen'],agent_policy_outcomes=4,pilot_decisions=2,original_selector_invocations=2+advanced,published_exercised_owners=16*sum(keeps.values()),proposal_production_jobs=49152*sum(keeps.values()),production_jobs=196608,compiled_provider_requests=requests,child_counter_sum_groups=groups_total,zero_child_task_clocks=zeros,global_remainder_ns=remainder,new_candidates=0,new_selector_policies=1,inferred_avoided_loss_credit_ns=0)
 for metric,value in facts.items():add('count',metric=metric,value=value)
 for metric,value in prep.items():add('preparation',metric=metric,value=value)
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);payload=stream.getvalue().encode();assert len(payload)<=1_000_000
 if min(balances)>0:cost=f'saves {min(balances)/1e9:.3f}–{max(balances)/1e9:.3f} s compared with full qualification'
 elif max(balances)<0:cost=f'costs {-max(balances)/1e9:.3f}–{-min(balances)/1e9:.3f} s more than full qualification'
 else:cost=f'has full-agent minus screened-agent costs of {min(balances)/1e9:+.3f} to {max(balances)/1e9:+.3f} s'
 text=(f'An eight-block SHA budget screen {cost} for 49,152 hot 1 MiB jobs at sixteen callers. It declines {screened}/2 trials early and advances {advanced}/2; screen/full policies retain {keeps["screen"]}/2 and {keeps["full"]}/2 proposals. Passing a screen still requires unchanged 32-block qualification; the prefix fee forecast is a heuristic, not proof of future loss. This reuses the earlier losing workload. Four sequential eight-vCPU KVM guests check {jobs_total:,} digests/receipts. Both policies preserve exercised owners and use the same seven component/native inputs, original selector and twelve application files. Screen compilation and the full {remainder/1e9:.3f} s observer remainder are charged to each standalone screen comparison. The full study balance is {(reference-clock)/1e9:+.3f} s versus two full-agent futures, with shared preparation once. No inferred avoided-loss credit; earlier studies, later authoring/reporting and lifetime profit are unpriced. Shared-host ordering and process/provider/test-API costs remain; sixteen callers share eight CPUs. Generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `results/{raw.name}/`.\n')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(payload);(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));(raw/'report.csv.gz').write_bytes(gzip.compress(payload));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw,a.report_dir)
