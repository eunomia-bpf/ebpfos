#!/usr/bin/env python3
"""Check retained versions after exec failures in a concurrently shared address space."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('concurrent_report',Path(__file__).resolve().parents[1]/'concurrent-mm-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,extra_child_calls=0):
 previous.report(raw,destination,extra_child_calls=3+extra_child_calls)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);failures=checks=transitions=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   grouped=lambda name:{(int(v['sequence']),int(v['slot'])):v for v in table(name)}
   parents=grouped('failed-exec-parents.csv');children=grouped('failed-exec-children.csv');before=grouped('concurrent-before.csv');keys={(i,s)for i in range(count)for s in [0,1]}
   assert len(parents)==len(children)==2*count and set(parents)==set(children)==keys
   attempts=table('failed-exec-attempts.csv');attempt_keys={(int(v['sequence']),int(v['slot']),int(v['attempt']))for v in attempts}
   assert len(attempts)==6*count and attempt_keys=={(i,s,j)for i,s in keys for j in range(3)}
   for key,parent in parents.items():
    child=children[key];pre=before[key]
    assert parent['checks']=='2'and child['checks']=='31'and parent['errors']==child['errors']=='0'
    assert child['before_kb']==child['after_kb']=='8'and child['pid']==pre['pid']==child['pgrp']
    assert parent['pid']==child['parent']==pre['parent']and parent['uid']==child['uid']==pre['uid']and parent['pgrp']==pre['parent_pgrp']
    assert int(parent['value'])==(100000*(key[0]+1)+key[1])+440002
   for v in attempts:
    child=children[int(v['sequence']),int(v['slot'])]
    assert v['errno']==['2','8','14'][int(v['attempt'])]and v['locked_kb']=='8'
    assert all(v[k]==child[k]for k in ['pid','parent','pgrp','uid'])
   failures+=6*count;checks+=66*count;transitions+=2*count
   for metric,number in [('failed_exec_attempts',6*count),('new_checks',66*count),('retained_mm_children',2*count)]:add(kind='failed exec with shared mm',run=run,arm=arm,metric=metric,value=number,detail='ENOENT, ENOEXEC and EFAULT preserve identity, shared private writes, seals and 8 KiB locks; mmap and munmap execute after each failure before a successful exec')
 for metric,number in [('failed_shared_mm_exec_attempts',failures),('failed_shared_mm_checks',checks),('failed_shared_mm_transitions',transitions)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-concurrent-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='concurrent_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-failed-shared-mm-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
