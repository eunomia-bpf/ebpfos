#!/usr/bin/env python3
"""Rebuild the time ledger and production contrasts from individual child counters."""
import argparse,csv,gzip,json,math
from collections import defaultdict,Counter
from fractions import Fraction as Q
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):
 opener=gzip.open if p.suffix=='.gz'else open
 with opener(p,'rt')as stream:return list(csv.DictReader(stream))
def stats(v,prefix):
 v=sorted(v);n=len(v);return{prefix+'_median':(v[(n-1)//2]+v[n//2])/2,prefix+'_p05':v[(n+19)//20-1],prefix+'_p95':v[(19*n+19)//20-1]}
def audit(raw,report):
 plan=record(raw/'plan.json.gz');source=Path(plan['source_run']);inputs=raw/'inputs';snapshots=0;expected={};elapsed={};qualification={};calib={};prod_wall={};prod_cpu={};keeps={};cpu_data={};wall_data={};jobs=groups=windows=requests=0
 for name in plan['snapshots']:assert gzip.decompress((inputs/name).read_bytes())==gzip.decompress((source/name).read_bytes());snapshots+=1
 assert record(inputs/'state.json.gz')['complete']and record(inputs/'supervisor-exit.json.gz')['returncode']==0
 prep=record(inputs/'preparation.json.gz');observer=record(inputs/'supervisor-exit.json.gz')['elapsed_ns'];source_plan=record(inputs/'plan.json.gz');assert(source_plan['future_jobs'],source_plan['callers'])==(49152,16)
 for copy in[1,2]:
  for mode in['full','screen']:
   label=f'copy-{copy}-{mode}';base=inputs/label;receipt=record(inputs/(label+'-command.json.gz'));assert'-enable-kvm'in receipt['argv']
   grouped=defaultdict(list);p_versions=set()
   for child in table(base/'jobs.csv.gz'):
    key=tuple(child[k]for k in['stage','size','owner_arm','block','ordinal']);grouped[key].append(child);jobs+=1;requests+=int(child['commands'])
    if child['stage']=='production':p_versions.add(int(child['version']))
   batch_rows=table(base/'batches.csv.gz');production=[];calibration=0
   for b in batch_rows:
    key=tuple(b[k]for k in['stage','size','owner_arm','block','ordinal']);children=grouped[key];assert len(children)==int(b['jobs'])==16 and{int(c['worker'])for c in children}==set(range(16));cpu=sum(int(c['task_clock_ns'])for c in children);assert cpu==int(b['task_clock_ns']);groups+=1
    if b['stage']=='calibration':calibration+=int(b['batch_ns'])
    if b['stage']=='production':production.append((int(b['block']),int(b['batch_ns']),cpu))
   production.sort();assert len(production)==3072 and{r[0]for r in production}==set(range(3072));wall_data[copy,mode]=[r[1]for r in production];cpu_data[copy,mode]=[r[2]for r in production]
   dc=table(base/'decision-cost.csv.gz')[0];outcome=table(base/'outcome.csv.gz')[0];q=int(dc['qualification_ns']);g=record(inputs/(label+'-elapsed.json.gz'))['ns'];w=sum(wall_data[copy,mode]);cpu=sum(cpu_data[copy,mode]);keep=int(outcome['keep']);assert p_versions=={3 if keep else 1}
   elapsed[copy,mode]=g;qualification[copy,mode]=q;calib[copy,mode]=calibration;prod_wall[copy,mode]=w;prod_cpu[copy,mode]=cpu;keeps[copy,mode]=keep
   expected['observed_cost',copy,mode]=dict(guest_ns=g,qualification_ns=q,calibration_batch_ns=calibration,other_qualification_ns=q-calibration,production_batch_wall_ns=w,production_child_CPU_ns=cpu,guest_residual_ns=g-q-w,production_jobs=49152,keep=keep)
 remainder=observer-prep['shared_ns']-prep['screen_extra_ns']-sum(elapsed.values());assert remainder>=0
 for copy in[1,2]:
  q=qualification[copy,'full']-qualification[copy,'screen'];c=calib[copy,'full']-calib[copy,'screen'];p=prod_wall[copy,'full']-prod_wall[copy,'screen'];g=elapsed[copy,'full']-elapsed[copy,'screen']
  residual_full=elapsed[copy,'full']-qualification[copy,'full']-prod_wall[copy,'full'];residual_screen=elapsed[copy,'screen']-qualification[copy,'screen']-prod_wall[copy,'screen'];residual=residual_full-residual_screen
  full=prep['shared_ns']+elapsed[copy,'full'];screen=prep['shared_ns']+prep['screen_extra_ns']+elapsed[copy,'screen']+remainder;balance=full-screen
  assert q+p+residual-prep['screen_extra_ns']-remainder==balance
  expected['cost_difference',copy,'']=dict(qualification_saving_ns=q,calibration_batch_saving_ns=c,other_qualification_saving_ns=q-c,production_batch_saving_ns=p,guest_residual_difference_ns=residual,guest_saving_ns=g,screen_compilation_ns=prep['screen_extra_ns'],observer_remainder_ns=remainder,charged_full_minus_screen_ns=balance,identity_residual_ns=0)
  for clock,data in[('wall',wall_data),('task-clock',cpu_data)]:
   a=data[copy,'full'];b=data[copy,'screen'];signed=[Q(x-y,16)for x,y in zip(a,b)];windows+=len(a)
   expected['production_comparison',copy,clock]=dict(matched_implementation=int(keeps[copy,'full']==keeps[copy,'screen']),paired_batches=3072,full_ns_per_job=Q(sum(a),49152),screen_ns_per_job=Q(sum(b),49152),screen_over_full=Q(sum(b),sum(a)),mean_full_minus_screen_ns_per_job=Q(sum(a)-sum(b),49152),nonpositive_savings_pairs=sum(x<=0 for x in signed),**stats([Q(y,x)for x,y in zip(a,b)],'ratio'),**stats(signed,'saving_ns_per_job'))
 source_proof=record(inputs/'independent-controls.json.gz');assert source_proof['checked_digests']==jobs and source_proof['child_counter_sum_groups']==groups and source_proof['compiled_provider_requests']==requests
 facts=dict(source_KVM_guests=4,source_checked_digests=jobs,source_production_jobs=196608,source_compiled_provider_requests=requests,observed_cost_cells=4,cost_decompositions=2,production_comparisons=4,paired_production_windows=windows,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
 for metric,value in facts.items():expected['count',metric,'']=dict(value=value)
 seen=set();numeric=0;counts=Counter()
 for row in table(report):
  kind=row['kind'];counts[kind]+=1
  key=(kind,row['metric'],'')if kind=='count'else(kind,int(row['copy']),row['mode']if kind=='observed_cost'else row['clock']if kind=='production_comparison'else'');assert key in expected and key not in seen;seen.add(key)
  for field,value in expected[key].items():assert math.isclose(float(row[field]),float(value),rel_tol=1e-12,abs_tol=1e-9),(key,field,row[field],value);numeric+=1
 assert seen==set(expected)and counts==dict(observed_cost=4,cost_difference=2,production_comparison=4,count=11)
 # The charged comparison must also match the previously verified top-level report.
 source_rows=table(inputs/'report.csv.gz')
 for copy in[1,2]:
  row=next(r for r in source_rows if r['kind']=='mode_cost'and int(r['copy'])==copy);assert int(row['full_minus_screen_ns'])==expected['cost_difference',copy,'']['charged_full_minus_screen_ns']
 proof=dict(**facts,source_snapshots_byte_equal=snapshots,source_child_counter_groups=groups,independent_numeric_fields=numeric,matched_production_pairs=sum(keeps[c,'full']==keeps[c,'screen']for c in[1,2]),signed_nonpositive_production_savings_pairs=sum(expected['production_comparison',c,k]['nonpositive_savings_pairs']for c in[1,2]for k in['wall','task-clock']))
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report',type=Path,default=HERE/'results.csv');a=p.parse_args();audit(a.raw.absolute(),a.report)
