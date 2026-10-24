#!/usr/bin/env python3
"""Keep the primary classification beside an explicitly post hoc sensitivity."""
import argparse,collections,csv,gzip,io,json,math
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def report(raw,dest=None):
 dest=dest or HERE;plan=record(raw/'snapshots/source-plan.json.gz');rows=[];readings=zeros_native=zeros_compiled=sums=0
 for label,function in plan['functions'].items():
  windows=collections.defaultdict(list)
  for copy in [1,2]:
   guest=raw/f'snapshots/copy-{copy}';cases=table(guest/(label+'-cases.csv.gz'));index={(r['arm'],int(r['block']),int(r['count']),int(r['workers'])):r for r in cases};children=collections.defaultdict(list);bad=set()
   for r in table(guest/(label+'-workers.csv.gz')):
    key=(r['arm'],int(r['block']),int(r['count']),int(r['workers']));children[key].append(r);readings+=1
    if int(r['cpu_ns'])==0:
     bad.add((int(r['workers']),int(r['count']),int(r['block'])))
     if r['arm']=='native':zeros_native+=1
     else:zeros_compiled+=1
   for key,r in index.items():assert sum(int(x['cpu_ns'])for x in children[key])==int(r['cpu_total_ns']);sums+=1
   for workers in [8,16]:
    for count in [16,64,256]:
     retained=[b for b in range(48)if(workers,0,b)not in bad and(workers,count,b)not in bad]
     for arm in ['native','compiled-a','compiled-b','compiled-c']:
      primary=sorted(F(int(index[arm,b,count,workers]['cpu_total_ns'])-int(index[arm,b,0,workers]['cpu_total_ns']),workers*64*count)for b in range(48));sensitivity=sorted(F(int(index[arm,b,count,workers]['cpu_total_ns'])-int(index[arm,b,0,workers]['cpu_total_ns']),workers*64*count)for b in retained);assert sensitivity
      windows[workers,count].append(dict(copy=copy,arm=arm,primary_p05=primary[2],sensitivity_p05=sensitivity[math.ceil(.05*len(sensitivity))-1],remaining_blocks=len(retained)))
  for(workers,count),values in sorted(windows.items()):
   c=[v for v in values if v['arm']!='native'];n=[v for v in values if v['arm']=='native'];rows.append(dict(kind='function_sensitivity',function=function,workers=workers,count=count,primary_compiled_all_six_positive_p05=int(all(v['primary_p05']>0 for v in c)),sensitivity_compiled_all_six_positive_p05=int(all(v['sensitivity_p05']>0 for v in c)),primary_native_all_two_positive_p05=int(all(v['primary_p05']>0 for v in n)),sensitivity_native_all_two_positive_p05=int(all(v['sensitivity_p05']>0 for v in n)),primary_compiled_p05_min_ns=float(min(v['primary_p05']for v in c)),sensitivity_compiled_p05_min_ns=float(min(v['sensitivity_p05']for v in c)),minimum_remaining_blocks=min(v['remaining_blocks']for v in values),removed_blocks_across_copies=sum(48-v['remaining_blocks']for v in n),scope='post hoc common-block removal when any native/compiled worker at zero/selected count reads zero;all primary samples retained;no preferred replacement or timer-cause inference'))
 for workers in [8,16]:
  for count in [16,64,256]:
   selected=[r for r in rows if r['kind']=='function_sensitivity'and r['workers']==workers and r['count']==count];rows.append(dict(kind='summary',workers=workers,count=count,primary_compiled=sum(r['primary_compiled_all_six_positive_p05']for r in selected),sensitivity_compiled=sum(r['sensitivity_compiled_all_six_positive_p05']for r in selected),primary_native=sum(r['primary_native_all_two_positive_p05']for r in selected),sensitivity_native=sum(r['sensitivity_native_all_two_positive_p05']for r in selected),changed_compiled_classifications=sum(r['primary_compiled_all_six_positive_p05']!=r['sensitivity_compiled_all_six_positive_p05']for r in selected)))
 changed=sum(r['changed_compiled_classifications']for r in rows if r['kind']=='summary')
 for k,v in dict(worker_CPU_readings=readings,zero_native_readings=zeros_native,zero_compiled_readings=zeros_compiled,exact_CPU_sum_groups=sums,function_cells=168,changed_compiled_classifications=changed,source_KVM_guests=2,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0).items():rows.append(dict(kind='count',metric=k,value=v))
 text=f'The short-call cohort retains {zeros_native} native and {zeros_compiled} compiled zero CPU readings among {readings:,} worker records. A post hoc sensitivity removes an entire comparison block from all four arms whenever any worker at either count has a zero reading; this changes {changed}/168 function/caller/count classifications based on positive observed fifth percentiles across all six compiled arm/copy groups. CSV keeps primary and sensitivity results side by side for 16/64/256 extra calls at eight/sixteen callers, including signed worst-group fifth percentiles and remaining sample counts. Primary results and all original zero samples remain unchanged. This test neither identifies the cause of zero readings nor validates timer accuracy, isolated call cost or confidence bounds. Two retained KVM guests supply all data; no new execution, controlled name, agent decision or benefit credit. Generic verifier extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `results/{raw.name}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,payload in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(payload))
 print(text,end='')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.absolute(),a.report_dir)
