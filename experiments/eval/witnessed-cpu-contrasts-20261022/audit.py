#!/usr/bin/env python3
"""Recompute every signed difference,ratio and eligibility from saved windows."""
import argparse,csv,gzip,io,json,math,tarfile
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(gzip.open(p,'rt')))
def middle(values):
 ordered=sorted(values);n=len(ordered);return (ordered[(n-1)//2]+ordered[n//2])/2
def audit(raw):
 raw=Path(raw).absolute();plan=record(raw/'plan.json.gz');source=raw/'source';original=record(source/'plan.json.gz');report=table(raw/'report.csv.gz');block_rows=table(raw/'signed-blocks.csv.gz');indexed={};fields=0;integer_fields=0;ratios_unavailable=0;nonpositive_compiled=nonpositive_native=0
 assert plan['new_KVM_boots']==plan['new_agent_decisions']==plan['new_agent_credit_ns']==0,'retrospective classification changed'
 assert original['workers']==[8,16]and original['counts']==[0,1,1024,16384]and original['blocks']==48 and original['replays']==16
 for copy in [1,2]:
  for fixture,function in original['functions'].items():
   rows=table(source/f'copy-{copy}'/(fixture+'-cases.csv.gz'));assert len(rows)==1536
   for r in rows:
    key=function,copy,r['arm'],int(r['workers']),int(r['count']),int(r['block']);assert key not in indexed;indexed[key]=r;assert int(r['requests'])==int(r['workers'])*16
 def cost(function,copy,arm,workers,count,block,clock):return int(indexed[function,copy,arm,workers,count,block]['cpu_total_ns'if clock=='task-clock'else'batch_ns'])
 def check(actual,expected):
  nonlocal fields
  fields+=1;assert math.isclose(float(actual),float(expected),rel_tol=2e-12,abs_tol=1e-9),(actual,str(expected))
 signed_index={}
 for r in block_rows:
  function,copy,arm,workers,clock,low,high,block=r['function'],int(r['copy']),r['arm'],int(r['workers']),r['clock'],int(r['low']),int(r['high']),int(r['block']);key=function,copy,arm,workers,clock,low,high,block;assert key not in signed_index
  c=cost(function,copy,arm,workers,high,block,clock)-cost(function,copy,arm,workers,low,block,clock);n=cost(function,copy,'native',workers,high,block,clock)-cost(function,copy,'native',workers,low,block,clock)
  assert int(r['compiled_difference_ns'])==c and int(r['native_difference_ns'])==n,'signed difference differs from raw windows';assert int(r['extra_calls'])==workers*16*(high-low);integer_fields+=3;signed_index[key]=(c,n)
 measures={}
 for r in report:
  if r['kind']!='contrast':continue
  function,copy,arm,workers,clock,low,high=r['function'],int(r['copy']),r['arm'],int(r['workers']),r['clock'],int(r['low']),int(r['high']);key=function,copy,arm,workers,clock,low,high;assert key not in measures;assert (low,high)in[(0,1),(1,1024),(1024,16384)]
  pairs=[signed_index[*key,b]for b in range(48)];c=[x for x,_ in pairs];n=[x for _,x in pairs];denominator=workers*16*(high-low);assert int(r['blocks'])==48 and int(r['extra_calls_per_batch'])==denominator;integer_fields+=2
  for label,values in [('compiled',c),('native',n)]:
   fractions=sorted(Fraction(x,denominator)for x in values);check(r[label+'_median_ns'],middle(fractions));check(r[label+'_p05_ns'],fractions[2]);check(r[label+'_p95_ns'],fractions[45]);assert int(r[label+'_nonpositive'])==sum(x<=0 for x in values);integer_fields+=1
  available=all(x>0 for x in n);positive=available and all(x>0 for x in c);assert int(r['ratio_available'])==available and int(r['all_positive'])==positive;integer_fields+=2
  if available:
   ratios=sorted(Fraction(x,y)for x,y in pairs);check(r['ratio_median'],middle(ratios));check(r['ratio_p05'],ratios[2]);check(r['ratio_p95'],ratios[45])
  else:assert all(not r[k]for k in ['ratio_median','ratio_p05','ratio_p95']);ratios_unavailable+=1
  nonpositive_compiled+=sum(x<=0 for x in c);nonpositive_native+=sum(x<=0 for x in n)
  measures[key]=dict(available=available,positive=positive,median=middle(ratios)if available else None,p95=ratios[45]if available else None)
 for r in report:
  if r['kind']not in ['eligibility','threshold']:continue
  workers,clock,low,high=int(r['workers']),r['clock'],int(r['low']),int(r['high']);groups=defaultdict(list)
  for (function,copy,arm,w,c,l,h),values in measures.items():
   if(w,c,l,h)==(workers,clock,low,high):groups[function].append(values)
  assert len(groups)==27 and all(len(v)==6 for v in groups.values())
  if r['kind']=='eligibility':expected=sum(all(x['available'if r['metric']=='ratio_available'else'positive']for x in group)for group in groups.values())
  else:
   cutoff=Fraction(100+int(r['percent']),100);key='median'if r['metric']=='ratio_median'else'p95';expected=sum(all(x['positive']and x[key]<=cutoff for x in group)for group in groups.values())
  assert int(r['value'])==expected;integer_fields+=1
 snapshots=0;original_source=Path(plan['source_run'])
 for p in source.rglob('*.gz'):
  assert p.read_bytes()==(original_source/p.relative_to(source)).read_bytes(),p.name;snapshots+=1
 archive_files=0
 with tarfile.open(raw/'source.tar.gz','r|gz')as archive:
  for member in archive:
   if member.isfile():assert archive.extractfile(member).read()==(raw/member.name).read_bytes();archive_files+=1
 assert len(measures)==1944 and len(signed_index)==93312 and len(indexed)==82944 and snapshots==archive_files==58
 proof=dict(independent_Fraction_fields=fields,independent_integer_fields=integer_fields,signed_block_pairs=len(signed_index),contrast_cells=len(measures),source_batch_windows=len(indexed),unavailable_ratio_cells=ratios_unavailable,nonpositive_compiled_differences=nonpositive_compiled,nonpositive_native_differences=nonpositive_native,source_snapshots_byte_equal=snapshots,closed_archive_files_equal=archive_files,new_KVM_boots=0,new_agent_decisions=0,new_agent_credit_ns=0)
 (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);a=p.parse_args();audit(a.raw)
