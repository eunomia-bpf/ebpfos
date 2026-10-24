#!/usr/bin/env python3
"""Retain the CPU difference for each actual input pack and request count."""
import argparse,collections,csv,gzip,io,json,math,statistics
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,dest=None):
 raw=raw.absolute();dest=dest or HERE;rows=[];paired_jobs=checked_batches=0;all_pairs=[]
 for study,prefix in [('mixed','mixed'),('large','uniform')]:
  source=raw/'snapshots'/study;fixtures=record(source/'pack-fixtures.json.gz')
  for copy in [1,2]:
   guest=source/f'{prefix}-{copy}';jobs=table(guest/'jobs.csv.gz');batches=table(guest/'batches.csv.gz');by_batch=collections.defaultdict(list)
   for r in jobs:
    key=tuple(r[k]for k in ['stage','workers','arm','block','replay','ordinal']);by_batch[key].append(r)
   for r in batches:
    part=by_batch[tuple(r[k]for k in ['stage','workers','arm','block','replay','ordinal'])];assert len(part)==int(r['jobs'])and sum(int(j['task_clock_ns'])for j in part)==int(r['task_clock_ns']);checked_batches+=1
   selected=[r for r in jobs if r['stage']=='timed'and int(r['workers'])in [8,16]and r['arm']=='selected'];native={(r['workers'],r['block'],r['replay'],r['worker']):r for r in jobs if r['stage']=='timed'and int(r['workers'])in [8,16]and r['arm']=='native-candidate'};groups=collections.defaultdict(list)
   for a in selected:
    b=native[a['workers'],a['block'],a['replay'],a['worker']];assert a['compiled']=='1'and b['compiled']=='0'and a['version']=='3'and b['version']=='1'
    for key in ['pack','hash','index_bytes','index_match','commands','calls','bytes']:assert a[key]==b[key]
    fact=fixtures[a['pack']];assert a['index_match']=='1'and a['hash']==fact['expected_hash']and int(a['index_bytes'])==fact['index_bytes'];assert int(a['commands'])>0
    item=dict(study=study,copy=copy,workers=int(a['workers']),pack=a['pack'],block=int(a['block']),replay=int(a['replay']),worker=int(a['worker']),compiled_CPU_ns=int(a['task_clock_ns']),native_CPU_ns=int(b['task_clock_ns']),component_requests=int(a['commands']),public_CRC_calls=int(a['calls']));groups[item['workers'],item['pack']].append(item);all_pairs.append(item)
   for(workers,pack),v in sorted(groups.items()):
    facts=fixtures[pack];cpu=sum(r['compiled_CPU_ns']for r in v);native_cpu=sum(r['native_CPU_ns']for r in v);requests=sum(r['component_requests']for r in v);api=sum(r['public_CRC_calls']for r in v);differences=sorted(r['compiled_CPU_ns']-r['native_CPU_ns']for r in v);paired_jobs+=len(v)
    rows.append(dict(kind='input_CPU_cost',study=study,copy=copy,workers=workers,pack=pack,source_bytes=facts['source_bytes'],packed_bytes=facts['pack_bytes'],matched_job_pairs=len(v),component_requests=requests,public_CRC_calls=api,requests_per_job=float(F(requests,len(v))),public_calls_per_job=float(F(api,len(v))),compiled_CPU_total_ns=cpu,native_CPU_total_ns=native_cpu,compiled_CPU_mean_ns_per_job=float(F(cpu,len(v))),native_CPU_mean_ns_per_job=float(F(native_cpu,len(v))),CPU_ratio_of_means=float(F(cpu,native_cpu)),CPU_difference_mean_ns_per_job=float(F(cpu-native_cpu,len(v))),CPU_difference_median_ns_per_job=statistics.median(differences),CPU_difference_p05_ns_per_job=differences[math.ceil(.05*len(v))-1],CPU_difference_p95_ns_per_job=differences[math.ceil(.95*len(v))-1],nonpositive_job_differences=sum(x<=0 for x in differences),whole_job_CPU_difference_ns_per_component_request=float(F(cpu-native_cpu,requests)),compiled_whole_job_CPU_ns_per_component_request=float(F(cpu,requests)),native_whole_job_CPU_ns_per_component_request=float(F(native_cpu,requests)),scope='whole Git/descendant CPU;per-request values divide whole-job CPU by actual component commands;not isolated CRC/body/binding costs;job tails are correlated empirical observations;no per-input wall attribution'))
 for k,v in dict(input_cells=len(rows),matched_job_pairs=paired_jobs,exact_child_CPU_sum_groups=checked_batches,source_KVM_guests=4,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0).items():rows.append(dict(kind='count',metric=k,value=v))
 def span(condition,key,scale=1):
  v=[r[key]/scale for r in rows if r['kind']=='input_CPU_cost'and condition(r)];return f'{min(v):.3f}–{max(v):.3f}'
 text=f'Input-specific whole Git CPU reveals what the mixed average hides: compiled/native ratios are {span(lambda r:r["study"]=="mixed"and r["pack"]!="uniform","CPU_ratio_of_means")}× for source/delta packs and {span(lambda r:r["study"]=="mixed"and r["pack"]=="uniform","CPU_ratio_of_means")}× for 2 MiB uniform input in the same mixed workload. Separate 16 MiB uniform runs give {span(lambda r:r["study"]=="large","CPU_ratio_of_means")}×. Their whole-job CPU differences are {span(lambda r:r["study"]=="large","CPU_difference_mean_ns_per_job",1e6)} ms/job, or {span(lambda r:r["study"]=="large","whole_job_CPU_difference_ns_per_component_request",1e3)} µs per observed component request; this normalization includes Git, adapter and test-API work and does not isolate function cost. Four retained KVM guests supply {paired_jobs:,} paired job outputs at eight/sixteen callers, with identical candidate C++, compiled objects and public adapter. Different studies are not a causal size comparison; mixed batch wall time is not allocated to individual inputs. Observed job tails are correlated, not confidence bounds; guest task-clock may include host descheduling and sixteen callers share eight CPUs. No new execution, candidate, coverage, decision or benefit credit. Generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,payload in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(payload))
 s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=list(all_pairs[0]),lineterminator='\n');w.writeheader();w.writerows(all_pairs);(raw/'job-pairs.csv.gz').write_bytes(gzip.compress(s.getvalue().encode()));print(text,end='')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw,a.report_dir)
