#!/usr/bin/env python3
"""Recompute input costs independently from original compressed guest counters."""
import argparse,collections,csv,gzip,io,json,math,sys,tarfile
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode()if p.suffix=='.gz'else p.read_text())))
def audit(raw,report=None):
 plan=record(raw/'plan.json.gz');assert record(raw/'state.json.gz')['complete'];output=table(report or raw/'report.csv.gz');source_files=archives=groups=pairs=numeric=inputs=0;reference=None;expected_rows={}
 names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','native-source.o','wkcrc.so','candidate-native.o','test-native','candidate.cpp','provider.cpp','test_native.cpp'}
 for study,prefix in [('mixed','mixed'),('large','uniform')]:
  source=Path(plan['sources'][study]);snap=raw/'snapshots'/study;fixtures=record(snap/'pack-fixtures.json.gz');artifacts=retained_work_members(source,names)
  if reference is None:reference=artifacts
  else:assert reference==artifacts
  for name,data in artifacts.items():assert gzip.decompress((snap/'inputs'/name).read_bytes())==data;inputs+=1
  for p in snap.rglob('*.gz'):
   if p.parent.name=='inputs':continue
   assert p.read_bytes()==(source/p.relative_to(snap)).read_bytes();source_files+=1
  assert record(snap/'state.json.gz')['complete']
  for copy in [1,2]:
   guest=snap/f'{prefix}-{copy}';assert gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()==b'0';counter=table(guest/'cpu-counter.csv.gz')[0];assert counter['counter']=='PERF_COUNT_SW_TASK_CLOCK'and counter['inherit']=='1'
   jobs=table(guest/'jobs.csv.gz');batches=table(guest/'batches.csv.gz');seen=collections.defaultdict(list)
   for j in jobs:seen[tuple(j[k]for k in ['stage','workers','arm','block','replay','ordinal'])].append(j)
   assert len(batches)==len(seen)
   for b in batches:
    children=seen[tuple(b[k]for k in ['stage','workers','arm','block','replay','ordinal'])];assert len(children)==int(b['jobs'])and int(b['task_clock_ns'])==sum(int(j['task_clock_ns'])for j in children);groups+=1
   matching=collections.defaultdict(dict)
   for j in jobs:
    if j['stage']!='timed'or int(j['workers'])not in [8,16]or j['arm']not in ['selected','native-candidate']:continue
    key=(int(j['workers']),int(j['block']),int(j['replay']),int(j['worker']));assert j['arm']not in matching[key];matching[key][j['arm']]=j
   by_input=collections.defaultdict(list)
   for(workers,block,replay,worker),arms in matching.items():
    assert set(arms)=={'selected','native-candidate'};left,right=arms['selected'],arms['native-candidate'];assert left['compiled']=='1'and right['compiled']=='0'and left['version']=='3'and right['version']=='1'
    for key in ['pack','commands','calls','bytes','hash','index_bytes','index_match']:assert left[key]==right[key]
    fact=fixtures[left['pack']];assert left['index_match']=='1'and left['hash']==fact['expected_hash']and int(left['index_bytes'])==fact['index_bytes'];assert int(left['commands'])>0
    by_input[workers,left['pack']].append((int(left['task_clock_ns']),int(right['task_clock_ns']),int(left['commands']),int(left['calls'])));pairs+=1
   for(workers,pack),values in by_input.items():
    n=len(values);c=sum(x[0]for x in values);native=sum(x[1]for x in values);requests=sum(x[2]for x in values);api=sum(x[3]for x in values);signed=sorted(x[0]-x[1]for x in values);fact=fixtures[pack]
    expected_rows[study,copy,workers,pack]=dict(source_bytes=fact['source_bytes'],packed_bytes=fact['pack_bytes'],matched_job_pairs=n,component_requests=requests,public_CRC_calls=api,requests_per_job=F(requests,n),public_calls_per_job=F(api,n),compiled_CPU_total_ns=c,native_CPU_total_ns=native,compiled_CPU_mean_ns_per_job=F(c,n),native_CPU_mean_ns_per_job=F(native,n),CPU_ratio_of_means=F(c,native),CPU_difference_mean_ns_per_job=F(c-native,n),CPU_difference_median_ns_per_job=F(signed[(n-1)//2]+signed[n//2],2),CPU_difference_p05_ns_per_job=signed[(n+19)//20-1],CPU_difference_p95_ns_per_job=signed[(19*n+19)//20-1],nonpositive_job_differences=sum(x<=0 for x in signed),whole_job_CPU_difference_ns_per_component_request=F(c-native,requests),compiled_whole_job_CPU_ns_per_component_request=F(c,requests),native_whole_job_CPU_ns_per_component_request=F(native,requests))
 measured=[r for r in output if r['kind']=='input_CPU_cost'];assert len(measured)==len(expected_rows)==16
 seen_rows=set()
 for r in measured:
  key=(r['study'],int(r['copy']),int(r['workers']),r['pack']);assert key not in seen_rows;seen_rows.add(key)
  for field,value in expected_rows[key].items():
   if isinstance(value,int):assert int(r[field])==value,(key,field)
   else:assert math.isclose(float(r[field]),float(value),rel_tol=2e-12,abs_tol=1e-6),(key,field)
   numeric+=1
 counts=dict(input_cells=16,matched_job_pairs=pairs,exact_child_CPU_sum_groups=groups,source_KVM_guests=4,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
 for metric,value in counts.items():r=[r for r in output if r['kind']=='count'and r['metric']==metric];assert len(r)==1 and int(r[0]['value'])==value;numeric+=1
 with tarfile.open(raw/'work.tar.gz')as archive:
  for member in archive.getmembers():
   if member.isfile():assert archive.extractfile(member).read()==(raw/member.name).read_bytes();archives+=1
 assert pairs==9216 and groups==5392 and inputs==26 and source_files==24 and archives==50
 proof=dict(**counts,independent_numeric_fields=numeric,source_counter_files_byte_equal=source_files,compiled_native_input_files_byte_equal=inputs,archive_files_byte_equal=archives,candidate_algorithms_byte_equal=True,public_adapter_byte_equal=True)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw,a.report)
