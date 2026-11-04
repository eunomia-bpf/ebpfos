#!/usr/bin/env python3
"""Report complete-job SHA control measurements and explicitly projected budgets."""
import argparse,csv,gzip,io,json
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent
ARMS=['original','unchanged','proposal']
KEY=['stage','size','workers','arm','block','replay','ordinal']
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))if p.exists()else[]
def median(v):return sorted(v)[len(v)//2]
def ns(clock):return int(Decimal(str(clock['seconds']))*10**9)
def report(run,dest=None):
 run=Path(run).absolute();dest=Path(dest or HERE);dest.mkdir(parents=True,exist_ok=True);plan=record(run/'plan.json.gz');state=record(run/'state.json.gz');fixtures=record(run/'fixtures.json.gz')if(run/'fixtures.json.gz').exists()else{};rows=[];copies={};alljobs=[];sums=0
 def add(kind,**values):rows.append(dict(kind=kind,**values))
 for copy in [1,2]:
  d=run/f'scale-{copy}';jobs=table(d/'jobs.csv.gz');batches=table(d/'batches.csv.gz');owners=table(d/'owners.csv.gz');groups=defaultdict(list);alljobs+=jobs
  for r in jobs:
   groups[tuple(r[k]for k in KEY)].append(r)
   if r['digest']!=fixtures[r['size']]or int(r['failures']):raise ValueError('digest or provider failure')
  for b in batches:
   parts=groups[tuple(b[k]for k in KEY)]
   if len(parts)!=int(b['jobs']):
    if not state['complete']:continue
    raise ValueError('incomplete child readback')
   if sum(int(r['task_clock_ns'])for r in parts)!=int(b['task_clock_ns']):raise ValueError('child CPU sum differs')
   sums+=1
  copies[copy]=(jobs,batches,owners)
  if (d/'control.rc.gz').exists():add('guest_outcome',copy=copy,value=gzip.decompress((d/'control.rc.gz').read_bytes()).decode().strip())
 for metric,value in dict(attempted_KVM_guests=state['KVM_attempts'],completed_KVM_guests=sum(bool(table(run/f'scale-{c}/complete.csv.gz'))for c in [1,2]),checked_digests=len(alljobs),provider_receipts=len(alljobs),private_owners=sum(len(x[2])for x in copies.values()),child_counter_sum_groups=sums,compiled_provider_requests=sum(int(r['commands'])for r in alljobs),zero_child_task_clocks=sum(int(r['task_clock_ns'])==0 for r in alljobs),new_agent_decisions=0,new_agent_credit_ns=0,complete=int(state['complete'])).items():add('count',metric=metric,value=value)
 fee=plan['prior_execution_prefix_ns']+ns(record(run/'clock.json.gz'))
 add('cost',metric='prior_execution_prefix_ns',value=plan['prior_execution_prefix_ns']);add('cost',metric='new_execution_prefix_ns',value=fee-plan['prior_execution_prefix_ns']);add('cost',metric='charged_execution_prefix_ns',value=fee,method=plan['cost_scope'])
 for copy,(jobs,batches,owners)in copies.items():
  for owner in owners:add('owner',copy=copy,**owner)
  if not state['complete']:continue
  cells=defaultdict(dict)
  for r in batches:
   if r['stage']=='timed':cells[int(r['workers']),r['arm']][int(r['block']),int(r['replay'])]=r
  for workers in plan['workers']:
   for clock,column in [('wall','batch_ns'),('task-clock','task_clock_ns')]:
    costs={arm:[int(r[column])for _,r in sorted(cells[workers,arm].items())]for arm in ARMS}
    for arm in ARMS:
     v=costs[arm];assert len(v)==48
     add('price',copy=copy,workers=workers,arm=arm,clock=clock,samples=len(v),total_ns=sum(v),ns_per_job=float(Fraction(sum(v),len(v)*workers)),median_batch_ns=median(v),method='48 whole-job batches;aggregate cost/jobs is not individual latency')
    for arm,reference in [('unchanged','original'),('proposal','original'),('proposal','unchanged')]:
     p=costs[arm];r=costs[reference];gain=100*(1-Fraction(sum(p),sum(r)));paired=[Fraction(x,y)for x,y in zip(p,r)];wins=sum(x*100<=y*95 for x,y in zip(p,r))
     add('comparison',copy=copy,workers=workers,arm=arm,reference=reference,clock=clock,samples=len(p),ratio=float(Fraction(sum(p),sum(r))),paired_median=float(median(paired)),gain_percent=float(gain),wins=wins,method='ratio of sums;paired upper median;wins require at least5percent reduction')
   wall={arm:[int(r['batch_ns'])//workers for _,r in sorted(cells[workers,arm].items())]for arm in ARMS};m={arm:median(v)for arm,v in wall.items()};signed=min(m['original'],m['unchanged'])-m['proposal'];wins={a:sum(p*100<=r*95 for p,r in zip(wall['proposal'],wall[a]))for a in ARMS[:2]};timing=all(100*m['proposal']<=95*m[a]and wins[a]>=36 for a in ARMS[:2])
   for horizon in [1024,8192]:
    credit=max(0,signed)*horizon;net=signed*horizon-fee
    add('budget_scenario',copy=copy,workers=workers,clock='wall',horizon=horizon,signed_difference_ns=signed,projected_credit_ns=credit,charged_prefix_ns=fee,projected_net_ns=net,timing_pass=int(timing),projected_cost_pass=int(credit>=fee),projected_keep=int(timing and credit>=fee),break_even_jobs=(fee+signed-1)//signed if signed>0 else '',method='retrospective scenario,floor(batch/workers),upper median,control-qualified minimum;no agent decision,future jobs or credit')
 for metric in ['placement','orders','CPU_scope','wall_scope','scope','cost_scope']:add('protocol',metric=metric,value=plan[metric])
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);payload=stream.getvalue().encode();assert len(payload)<=1_000_000
 if state['complete']:
  def span(**f):
   v=[r['gain_percent']for r in rows if r['kind']=='comparison'and all(r.get(k)==v for k,v in f.items())];return f'{min(v):.2f}–{max(v):.2f}'
  scenarios=[r for r in rows if r['kind']=='budget_scenario'];passed=len({(r['copy'],r['workers'])for r in scenarios if r['timing_pass']});keeps=sum(r['projected_keep']for r in scenarios);control=[r['ratio']for r in rows if r['kind']=='comparison'and r['arm']=='unchanged'and r['clock']=='task-clock']
  paragraph=f'At eight/sixteen callers, retained SHA batch128 reduces complete OpenSSL job task-clock by {span(arm="proposal",reference="original",clock="task-clock")}% versus original batch16 and {span(arm="proposal",reference="unchanged",clock="task-clock")}% versus unchanged batch16; unchanged/original CPU ratios are {min(control):.3f}–{max(control):.3f}x. Two concurrent eight-vCPU KVM guests check {len(alljobs):,} exact digests with96 private owners on64MiB hot files,48 paired batches per arm/caller count. Only {passed}/4 caller/copy cells pass both wall-time comparisons; {keeps}/8 retrospective1,024/8,192-job budgets pass timing plus {fee/1e9:.3f}s recorded execution prefixes. These are forced qualification measurements and projections,not agent decisions or observed payback. Compiled manager publishes both replacements; retained Linux bodies and provider unchanged. Child task-clock excludes controller CPU,includes descendants and possible host descheduling; HPET wall includes counter setup. Costs include process/file/provider/test-API work,not isolated SHA calls. Shared16-core host;16 callers share8 guest CPUs. Generic verifier extensions/cap2048 versus upstream256; whole compiled-kernel overhead unmeasured. Final archival/report/audit,earlier development,further qualification/rollout and billing remain unpriced;zero new agent credit.'

 else:paragraph=f'SHA unchanged-control attempt stopped during {state["phase"]}: '+str(state.get('error','incomplete'))+f'. {len(alljobs)} complete job readbacks retained;no complete control comparison,agent decision or credit.'
 paragraph+=f' [CSV](results.csv); raw `results/{run.name}/`.\n';(dest/'results.csv').write_bytes(payload);(dest/'analysis.md').write_text(paragraph);(run/'report.csv.gz').write_bytes(gzip.compress(payload));(run/'analysis.md.gz').write_bytes(gzip.compress(paragraph.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.run,a.report_dir)
