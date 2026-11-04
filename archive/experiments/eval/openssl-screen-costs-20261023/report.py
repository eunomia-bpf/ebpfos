#!/usr/bin/env python3
"""Keep observed qualification, production and unassigned costs separate."""
import argparse,csv,gzip,io,json,math
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def tails(values,prefix):
 v=sorted(values);n=len(v);return{prefix+'_median':float((v[(n-1)//2]+v[n//2])/2),prefix+'_p05':float(v[math.ceil(.05*n)-1]),prefix+'_p95':float(v[math.ceil(.95*n)-1])}
def build(raw):
 inputs=raw/'inputs';prep=record(inputs/'preparation.json.gz');clock=record(inputs/'supervisor-exit.json.gz')['elapsed_ns'];rows=[];guest={};qualification={};calibration={};wall={};cpu={};blocks={};outcomes={}
 for copy in[1,2]:
  for mode in['full','screen']:
   label=f'copy-{copy}-{mode}';part=inputs/label;batches=table(part/'batches.csv.gz');prod=sorted((r for r in batches if r['stage']=='production'),key=lambda r:int(r['block']));assert len(prod)==3072
   guest[copy,mode]=record(inputs/(label+'-elapsed.json.gz'))['ns'];qualification[copy,mode]=int(table(part/'decision-cost.csv.gz')[0]['qualification_ns']);calibration[copy,mode]=sum(int(r['batch_ns'])for r in batches if r['stage']=='calibration');wall[copy,mode]=sum(int(r['batch_ns'])for r in prod);cpu[copy,mode]=sum(int(r['task_clock_ns'])for r in prod);blocks[copy,mode]=prod;outcomes[copy,mode]=table(part/'outcome.csv.gz')[0]
   residual=guest[copy,mode]-qualification[copy,mode]-wall[copy,mode]
   rows.append(dict(kind='observed_cost',copy=copy,mode=mode,guest_ns=guest[copy,mode],qualification_ns=qualification[copy,mode],calibration_batch_ns=calibration[copy,mode],other_qualification_ns=qualification[copy,mode]-calibration[copy,mode],production_batch_wall_ns=wall[copy,mode],production_child_CPU_ns=cpu[copy,mode],guest_residual_ns=residual,production_jobs=49152,keep=outcomes[copy,mode]['keep'],scope='qualification includes startup and boundary checks;other qualification is a remainder;guest residual includes checking/final selector/publication/boot/transport/teardown'))
 remainder=clock-prep['shared_ns']-prep['screen_extra_ns']-sum(guest.values());assert remainder>=0
 for copy in[1,2]:
  q=qualification[copy,'full']-qualification[copy,'screen'];c=calibration[copy,'full']-calibration[copy,'screen'];p=wall[copy,'full']-wall[copy,'screen'];g=guest[copy,'full']-guest[copy,'screen'];residual=g-q-p;balance=g-prep['screen_extra_ns']-remainder
  rows.append(dict(kind='cost_difference',copy=copy,qualification_saving_ns=q,calibration_batch_saving_ns=c,other_qualification_saving_ns=q-c,production_batch_saving_ns=p,guest_residual_difference_ns=residual,guest_saving_ns=g,screen_compilation_ns=prep['screen_extra_ns'],observer_remainder_ns=remainder,charged_full_minus_screen_ns=balance,identity_residual_ns=balance-(q+p+residual-prep['screen_extra_ns']-remainder),scope='signed full minus screen;each standalone screen charged entire observer remainder;components reconcile as means/totals,not medians;balances not additive'))
  matched=int(outcomes[copy,'full']['keep']==outcomes[copy,'screen']['keep'])
  for clock_name,column in[('wall','batch_ns'),('task-clock','task_clock_ns')]:
   a=[int(r[column])for r in blocks[copy,'full']];b=[int(r[column])for r in blocks[copy,'screen']];signed=[F(x-y,16)for x,y in zip(a,b)]
   rows.append(dict(kind='production_comparison',copy=copy,clock=clock_name,matched_implementation=matched,paired_batches=len(a),full_ns_per_job=float(F(sum(a),49152)),screen_ns_per_job=float(F(sum(b),49152)),screen_over_full=float(F(sum(b),sum(a))),mean_full_minus_screen_ns_per_job=float(F(sum(a)-sum(b),49152)),nonpositive_savings_pairs=sum(x<=0 for x in signed),**tails([F(y,x)for x,y in zip(a,b)],'ratio'),**tails(signed,'saving_ns_per_job'),scope='same workload;matched implementation only when both policies keep or both decline;paired block labels from sequential guests,not simultaneous controls;wall/job is reciprocal throughput,not individual latency'))
 facts=record(inputs/'independent-controls.json.gz')
 for metric,value in dict(source_KVM_guests=facts['actual_KVM_boots'],source_checked_digests=facts['checked_digests'],source_production_jobs=facts['production_jobs'],source_compiled_provider_requests=facts['compiled_provider_requests'],observed_cost_cells=4,cost_decompositions=2,production_comparisons=4,paired_production_windows=12288,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0).items():rows.append(dict(kind='count',metric=metric,value=value))
 return rows

def paragraph(rows,raw):
 costs=[r for r in rows if r['kind']=='cost_difference']
 def seconds(field):
  v=[r[field]/1e9 for r in costs];return f'{min(v):+.3f} to {max(v):+.3f}'
 production=[r for r in rows if r['kind']=='production_comparison'and r['clock']=='task-clock'and r['matched_implementation']];ratios=[r['screen_over_full']for r in production]
 kept=sum(int(r['keep'])for r in rows if r['kind']=='observed_cost');decision='All four guests decline the proposal.'if not kept else f'{kept}/4 guests retain the proposal.'
 matching=(f'Matched production pairs have screen/full CPU ratios {min(ratios):.3f}–{max(ratios):.3f}x.'if ratios else'No production pair matches implementations.')
 facts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 return(f'SHA budget screening saves {seconds("qualification_saving_ns")} s of qualification, including {seconds("calibration_batch_saving_ns")} s in timed calibration batches. Observed production-batch savings range {seconds("production_batch_saving_ns")} s; total guest savings range {seconds("guest_saving_ns")} s. Screen-only compilation and {costs[0]["observer_remainder_ns"]/1e9:.3f} s of initial archive/readback remainder give charged balances {seconds("charged_full_minus_screen_ns")} s against full qualification. {decision} {matching} CSV preserves signed differences, paired empirical tails and the exact cost identity. Qualification includes startup and boundary checking; guest residual is not isolated loader cost. Sequential guests and shared-host variation prevent causal attribution of production drift. {facts["source_KVM_guests"]} retained KVM guests checked {facts["source_checked_digests"]:,} digests and {facts["source_production_jobs"]:,} production jobs; no new execution, decision or savings credit. Generic verifier extensions/cap 2,048 versus upstream 256 remain; whole compiled-kernel overhead and lifetime profit are unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/`.\n')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();rows=build(a.raw);a.report_dir.mkdir(parents=True,exist_ok=True);fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;text=paragraph(rows,a.raw)
 (a.report_dir/'results.csv').write_bytes(data);(a.report_dir/'analysis.md').write_text(text);(a.raw/'report.csv.gz').write_bytes(gzip.compress(data));(a.raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()))
if __name__=='__main__':main()
