#!/usr/bin/env python3
"""Retain the actual RCU and variable-array refusals without execution credit."""
import argparse,csv,gzip,json,re
from pathlib import Path

def read(path):return gzip.decompress(path.read_bytes())
def report(raw,destination):
 rows=[]
 def add(kind,run='',function='',metric='',value='',detail=''):
  rows.append(dict(kind=kind,run=run,function=function,metric=metric,value=value,detail=detail))
 source=json.loads(read(raw/'closure-pipeline/independent-verified.json.gz'))
 assert {r['function']for r in source}=={'in_group_p','in_egroup_p','groups_search'}
 for row in source:
  verdict=row['verdict'];assert verdict['admitted']and verdict['stock_verifier_attempted']
  add('source-body admission','closure-pipeline',row['function'],'load_instructions',verdict['load_instructions'],'source-body acceptance does not establish native invocation context')
 total=0
 for run in ['initial-batches','protected-batches','final-batches']:
  root=raw/run
  for arm in ['native','compiled']:
   statuses=list(csv.DictReader(read(root/arm/'workload-status.csv.gz').decode().splitlines()))
   assert len(statuses)==(1 if arm=='native'else 7)and all(r['rc']=='0'for r in statuses)
   for index in range(len(statuses)):assert read(root/arm/f'workload-{index}.log.gz').strip()==b'2304 permission checks and 1030 inherited group values pass'
   total+=len(statuses)*3334
   add('native fallback differential',run,metric=arm+'_checks',value=len(statuses)*3334,detail='2304 permission decisions and1030 group values/window; no compiled group-reader credit')
  replies=[json.loads(line)for line in read(root/'compiled/command-replies.jsonl.gz').splitlines()]
  assert len(replies)==6 and all(not r['active']for r in replies)
  for reply in replies[:2]:
   for result in reply['functions']:add('refusal',run,result['function'],result['stage'],result['errno'],result['reason'])
  counts=list(csv.DictReader(read(root/'compiled/call-counts.csv.gz').decode().splitlines()))
  assert not any(int(r['calls'])for r in counts)
 for name in ['candidate1','candidate2']:
  text=read(raw/'final-batches/compiled'/(name+'.verifier.gz')).decode()
  assert 'invalid variable offset'in text
  add('actual verifier refusal','final-batches',metric=name,value='ptr_group_info variable offset',detail='ordinary million-instruction budget unchanged; no complete replacement admission')
 initial=json.loads(read(raw/'initial-pipeline/compiled.json.gz'))
 assert all('Unknown command line argument' in row['diagnostic']for row in initial)
 add('tool refusal','initial-pipeline',metric='closure_option',value='old extractor lacks --direct-call-closure',detail='rebuilt committed extractor; no canonical IR/BTF/image copy')
 for metric,value in [('source_roots_admitted',3),('new_bound_names',0),('compiled_group_reader_entries',0),('native_fallback_checks',total)]:add('summary',metric=metric,value=value)
 destination.parent.mkdir(parents=True,exist_ok=True)
 with destination.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
 print(dict(native_fallback_checks=total,new_bound_names=0))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--csv',type=Path,required=True);a=p.parse_args();report(a.raw,a.csv)
