#!/usr/bin/env python3
"""Independently recompute shared zero-counter exclusions and primary comparisons."""
import argparse,collections,csv,gzip,json,math,tarfile
from fractions import Fraction as F
from pathlib import Path

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')if p.suffix=='.gz'else p.open()))
def audit(raw,report=None):
 source=Path(record(raw/'plan.json.gz')['source_run']);plan=record(raw/'snapshots/source-plan.json.gz');output=table(report or raw/'report.csv.gz');actual={(r['function'],int(r['workers']),int(r['count'])):r for r in output if r['kind']=='function_sensitivity'};assert len(actual)==168;readings=zn=zc=groups=numeric=files=archives=0;expected={}
 assert(raw/'snapshots/source-plan.json.gz').read_bytes()==(source/'plan.json.gz').read_bytes();files+=1
 for label,function in plan['functions'].items():
  values=collections.defaultdict(list)
  for copy in [1,2]:
   data={}
   for suffix in ['cases','workers']:
    name=f'copy-{copy}/{label}-{suffix}.csv.gz';p=raw/'snapshots'/name;assert p.read_bytes()==(source/name).read_bytes();files+=1;data[suffix]=table(p)
   index={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in data['cases']};children=collections.defaultdict(list);zeros=collections.Counter()
   for r in data['workers']:
    key=(r['arm'],int(r['block']),int(r['count']),int(r['workers']));children[key].append(r);readings+=1
    if int(r['cpu_ns'])==0:zeros[int(r['workers']),int(r['block']),int(r['count'])]+=1;zn+=r['arm']=='native';zc+=r['arm']!='native'
   for key,r in index.items():assert len(children[key])==int(r['workers'])and int(r['cpu_total_ns'])==sum(int(x['cpu_ns'])for x in children[key]);groups+=1
   for workers in [8,16]:
    for count in [16,64,256]:
     blocks=[b for b in range(48)if not zeros[workers,b,0]and not zeros[workers,b,count]]
     for arm in ['native','compiled-a','compiled-b','compiled-c']:
      def fifth(selected):
       ordered=sorted(F(int(index[arm,b,count,workers]['cpu_total_ns'])-int(index[arm,b,0,workers]['cpu_total_ns']),workers*64*count)for b in selected);return ordered[(len(ordered)+19)//20-1]
      values[workers,count].append((arm,fifth(range(48)),fifth(blocks),len(blocks)))
  for(workers,count),v in values.items():
   c=[x for x in v if x[0]!='native'];n=[x for x in v if x[0]=='native'];expected[function,workers,count]=dict(primary_compiled_all_six_positive_p05=int(all(x[1]>0 for x in c)),sensitivity_compiled_all_six_positive_p05=int(all(x[2]>0 for x in c)),primary_native_all_two_positive_p05=int(all(x[1]>0 for x in n)),sensitivity_native_all_two_positive_p05=int(all(x[2]>0 for x in n)),primary_compiled_p05_min_ns=min(x[1]for x in c),sensitivity_compiled_p05_min_ns=min(x[2]for x in c),minimum_remaining_blocks=min(x[3]for x in v),removed_blocks_across_copies=sum(48-x[3]for x in n))
 for key,v in expected.items():
  for field,value in v.items():
   if isinstance(value,int):assert int(actual[key][field])==value
   else:assert math.isclose(float(actual[key][field]),float(value),rel_tol=1e-12,abs_tol=1e-12)
   numeric+=1
 primary=table(source/'report.csv.gz');changed=0
 for workers in [8,16]:
  for count in [16,64,256]:
   v=[x for k,x in expected.items()if k[1:]==(workers,count)];want=dict(primary_compiled=sum(x['primary_compiled_all_six_positive_p05']for x in v),sensitivity_compiled=sum(x['sensitivity_compiled_all_six_positive_p05']for x in v),primary_native=sum(x['primary_native_all_two_positive_p05']for x in v),sensitivity_native=sum(x['sensitivity_native_all_two_positive_p05']for x in v),changed_compiled_classifications=sum(x['primary_compiled_all_six_positive_p05']!=x['sensitivity_compiled_all_six_positive_p05']for x in v));r=next(r for r in output if r['kind']=='summary'and int(r['workers'])==workers and int(r['count'])==count)
   for field,value in want.items():assert int(r[field])==value;numeric+=1
   original=next(r for r in primary if r['kind']=='resolution'and int(r['workers'])==workers and int(r['count'])==count);assert want['primary_compiled']==int(original['compiled_all_six_positive_p05'])and want['primary_native']==int(original['native_all_two_positive_p05']);changed+=want['changed_compiled_classifications']
 counts=dict(worker_CPU_readings=readings,zero_native_readings=zn,zero_compiled_readings=zc,exact_CPU_sum_groups=groups,function_cells=168,changed_compiled_classifications=changed,source_KVM_guests=2,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0)
 for metric,value in counts.items():r=next(r for r in output if r['kind']=='count'and r['metric']==metric);assert int(r['value'])==value;numeric+=1
 with tarfile.open(raw/'work.tar.gz')as archive:
  for member in archive.getmembers():
   if member.isfile():assert archive.extractfile(member).read()==(raw/member.name).read_bytes();archives+=1
 assert readings==1032192 and zn==74 and zc==17 and groups==86016 and files==archives==113
 proof=dict(**counts,independent_numeric_fields=numeric,source_files_byte_equal=files,archive_files_byte_equal=archives,primary_resolution_fields_equal=12);(raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.raw.absolute(),a.report)
