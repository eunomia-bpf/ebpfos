#!/usr/bin/env python3
"""Check the overview against original guest counters and prior price readers."""
import argparse,collections,csv,gzip,json,math,tarfile,sys
from fractions import Fraction as F
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members

def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def mid(v):
 v=sorted(v);n=len(v);return(v[(n-1)//2]+v[n//2])/2

def audit(raw,path):
 plan=record(raw/'plan.json.gz');functions=plan['functions'];assert len(functions)==28 and plan['new_KVM_boots']==plan['new_agent_decisions']==plan['new_savings_credit_ns']==0;snap=raw/'snapshots';equal=0;expected={};fields=0;cells=table(raw/'cells.csv.gz');actual={(r['function'],int(r['copy']),r['arm'],int(r['workers']),r['mode']):r for r in cells};assert len(actual)==len(cells)==672
 sources={k:Path(v)for k,v in plan['sources'].items()}
 for label,function in functions.items():
  high=sources['scale']if label!='dentry'else sources['readonly']/'cpu-scale'
  for copy in [1,2]:
   for mode,source,low,upper,burst in [('high',high,1024,16384,16),('low',sources['low'],0,1,1024)]:
    rel=f'copy-{copy}/{label}-cases.csv.gz';assert(snap/mode/rel).read_bytes()==(source/rel).read_bytes();equal+=1;data=table(source/rel);idx={}
    for r in data:
     key=r['arm'],int(r['workers']),int(r['count']),int(r['block']);assert key not in idx;idx[key]=int(r['cpu_total_ns']);assert int(r['requests'])==int(r['workers'])*burst and int(r['replays'])==burst
    for workers in [8,16]:
     unit=workers*burst*(upper-low);native=[F(idx['native',workers,upper,b]-idx['native',workers,low,b],unit)for b in range(48)]
     for arm in ['compiled-a','compiled-b','compiled-c']:
      values=[F(idx[arm,workers,upper,b]-idx[arm,workers,low,b],unit)for b in range(48)];ordered=sorted(values);excess=[a-b for a,b in zip(values,native)];positive=all(a>0 and b>0 for a,b in zip(values,native));ratios=sorted(a/b for a,b in zip(values,native))if positive else[];v=dict(median_ns=mid(values),p05_ns=ordered[2],p95_ns=ordered[45],native_median_ns=mid(native),all_positive=int(positive),ratio_median=mid(ratios)if positive else'',ratio_p95=ratios[45]if positive else'',excess_median_ns=mid(excess),excess_nonpositive_pairs=sum(x<=0 for x in excess));key=function,copy,arm,workers,mode;expected[key]=v
      for col,value in v.items():
       if value=='':assert actual[key][col]==''
       else:assert math.isclose(float(actual[key][col]),float(value),rel_tol=1e-12,abs_tol=1e-12),(key,col);fields+=1
 # Existing independent report readers are a second check on interval/clock units.
 refs={}
 for r in table(snap/'high-prices.csv.gz'):
  if r['kind']=='contrast'and r['clock']=='task-clock'and r['low']=='1024'and r['high']=='16384':refs[r['function'],int(r['copy']),r['arm'],int(r['workers']),'high']={k:r[v]for k,v in [('median_ns','compiled_median_ns'),('p05_ns','compiled_p05_ns'),('p95_ns','compiled_p95_ns'),('native_median_ns','native_median_ns'),('ratio_median','ratio_median'),('ratio_p95','ratio_p95')]}
 readonly=table(snap/'readonly-prices.csv.gz');natives={(r['copy'],r['workers']):r['median_ns']for r in readonly if r['kind']=='scale_price'and r['clock']=='task-clock'and r['arm']=='native'}
 for r in readonly:
  if r['kind']=='scale_price'and r['clock']=='task-clock'and r['arm'].startswith('compiled'):refs['d_op_flags',int(r['copy']),r['arm'],int(r['workers']),'high']={k:r[k]for k in ['median_ns','p05_ns','p95_ns','ratio_median','ratio_p95']};refs['d_op_flags',int(r['copy']),r['arm'],int(r['workers']),'high']['native_median_ns']=natives[r['copy'],r['workers']]
 for r in table(snap/'low-prices.csv.gz'):
  if r['kind']=='one_minus_zero'and r['clock']=='task-clock'and r['arm'].startswith('compiled'):refs[r['function'],int(r['copy']),r['arm'],int(r['workers']),'low']={k:r[k]for k in ['median_ns','p05_ns','p95_ns']}
 assert len(refs)==672;prior=0
 for key,v in refs.items():
  for col,value in v.items():assert math.isclose(float(expected[key][col]),float(value),rel_tol=1e-12,abs_tol=1e-12),(key,col);prior+=1
 rows=list(csv.DictReader(path.open()));assert len(rows)==56 and len({(r['function'],r['workers'])for r in rows})==56;summary=0
 for r in rows:
  function=r['function'];workers=int(r['workers']);high=[v for(f,_,_,w,m),v in expected.items()if f==function and w==workers and m=='high'];low=[v for(f,_,_,w,m),v in expected.items()if f==function and w==workers and m=='low'];assert len(high)==len(low)==6
  want=dict(loaded_instances_per_study=6,high_calls_low=1024,high_calls_high=16384,high_burst=16,high_positive_cells=sum(v['all_positive']for v in high),high_compiled_ns_min=min(v['median_ns']for v in high),high_compiled_ns_max=max(v['median_ns']for v in high),high_native_ns_min=min(v['native_median_ns']for v in high),high_native_ns_max=max(v['native_median_ns']for v in high),high_ratio_median_worst=max(v['ratio_median']for v in high),high_ratio_p95_worst=max(v['ratio_p95']for v in high),high_excess_ns_min=min(v['excess_median_ns']for v in high),high_excess_ns_max=max(v['excess_median_ns']for v in high),high_excess_nonpositive_cells=sum(v['excess_median_ns']<=0 for v in high),high_excess_nonpositive_pairs=sum(v['excess_nonpositive_pairs']for v in high),low_calls_low=0,low_calls_high=1,low_burst=1024,low_compiled_increment_ns_min=min(v['median_ns']for v in low),low_compiled_increment_ns_max=max(v['median_ns']for v in low),low_interval_covers_zero_cells=sum(v['p05_ns']<=0<=v['p95_ns']for v in low),low_nonpositive_median_cells=sum(v['median_ns']<=0 for v in low),low_positive_p05_all_instances=int(all(v['p05_ns']>0 for v in low)))
  for pct in [10,25,50]:want['high_within_'+str(pct)+'_percent_native']=int(all(v['all_positive']and v['ratio_median']<=F(100+pct,100)for v in high))
  for col,value in want.items():assert math.isclose(float(r[col]),float(value),rel_tol=1e-12,abs_tol=1e-12),(function,workers,col);summary+=1
 names={n for label in functions if label!='dentry'for n in [label+'.o',label+'/native.o',label+'/native-source.o',label+'/paired-control.cpp']};inputs=retained_work_members(sources['scale'],names);inputs.update(retained_work_members(sources['readonly']/'cpu-scale',{'dentry.o','dentry/native.o','dentry/native-source.o','dentry/paired-control.cpp'}));low=retained_work_members(sources['low'],set(inputs));assert inputs==low and len(inputs)==112
 for name,data in inputs.items():assert gzip.decompress((snap/'inputs'/name).read_bytes())==data
 archived=0
 with tarfile.open(raw/'work.tar.gz','r|gz')as t:
  for member in t:
   if member.isfile():assert t.extractfile(member).read()==(raw/member.name).read_bytes();archived+=1
 assert archived==230
 proof=dict(functions=28,summary_rows=56,high_cells=336,low_cells=336,original_guest_counter_fields=fields,prior_price_fields_equal=prior,independent_summary_fields=summary,source_case_files_byte_equal=equal,input_artifacts_byte_equal=112,archive_files_byte_equal=archived,source_KVM_guests=6,new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0,high_positive_cells=sum(v['all_positive']for k,v in expected.items()if k[-1]=='high'),low_intervals_cover_zero=sum(v['p05_ns']<=0<=v['p95_ns']for k,v in expected.items()if k[-1]=='low'))
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));(raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(json.dumps(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();audit(a.raw.absolute(),a.report)
