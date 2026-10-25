#!/usr/bin/env python3
"""One CSV from a shared-runtime process-version measurement."""
import argparse,csv,gzip,json,random,statistics,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
from runtime.process.task_cohort import collect

def table(root,arm,name):
 return list(csv.DictReader(gzip.decompress((root/arm/(name+'.gz')).read_bytes()).decode().splitlines()))

def interval(values):
 rng=random.Random(20261020)
 samples=sorted(statistics.median(rng.choices(values,k=len(values)))for _ in range(10000))
 return samples[249],samples[9749]

def report(raw,destination,observed="observed",units=(8,100)):
 output=[];all_queries=0;all_checks=0;minimum_overlap=None
 def add(kind,run='',arm='',group='',cell='',baseline='',metric='',value='',low='',high='',detail=''):
  output.append(dict(kind=kind,run=run,arm=arm,group=group,cell=cell,baseline=baseline,metric=metric,value=value,low=low,high=high,detail=detail))
 for run in [observed,'priced-1','priced-2']:
  root=raw/run;plan=json.loads(gzip.decompress((root/'plan.json.gz').read_bytes()));check_plan(plan,root)
  assert ('observer.o'in plan['files'])==(run==observed)
  blocks=1 if run==observed else 32
  for arm in ['native','compiled']:
   pairs=table(root,arm,'pairs.csv');assert len(pairs)==blocks*5
   groups=[table(root,arm,f'applications-{g}.csv')for g in range(2)]
   assert all(len(data)==len(pairs)for data in groups)
   identities=[]
   for group,data in enumerate(groups):
    assert len({r['pid']for r in data})==1
    for row,pair in zip(data,pairs):
     assert row['errors']==pair['errors']=='0'and row['pid']==row['pgrp']
     assert (row['sequence'],row['block'],row['cell'])==(pair['sequence'],pair['block'],pair['cell'])
     assert int(row['queries'])==int(row['units'])==units[group]
     cell=row['cell'];selected=0 if cell=='native'else 1 if cell=='unchanged'else 2 if cell=='eager'else (1 if group else 2)if cell=='per-process'else (2 if group else 1)
     assert int(row['version'])==(selected if arm=='compiled'else 0)
     all_queries+=int(row['queries'])
    checks=table(root,arm,f'checks-{group}.csv');assert len(checks)==16 and all(r['errors']=='0'for r in checks);all_checks+=len(checks)
    obj=table(root,arm,f'object-{group}.csv');assert len(obj)==1 and obj[0]['access']=='0'and int(obj[0]['bytes'])==67268608
    identities.append((obj[0]['device'],obj[0]['inode']))
    add('shared object',run,arm,group,metric='device:inode',value=':'.join(identities[-1]),detail='read-only inode; per-process VMAs; Linux references retain file/page-cache state')
   assert identities[0]==identities[1]and identities[0][1]!='0'
   assert groups[0][0]['pid']!=groups[1][0]['pid']
   for first,second,pair in zip(*groups,pairs):
    overlap=min(int(first['end_ns']),int(second['end_ns']))-max(int(first['begin_ns']),int(second['begin_ns']))
    assert overlap==int(pair['overlap_ns'])and overlap>0
    minimum_overlap=overlap if minimum_overlap is None else min(minimum_overlap,overlap)
   for cell in ['native','unchanged','eager','per-process','reverse']:
    values=[int(r['makespan_ns'])for r in pairs if r['cell']==cell];assert len(values)==blocks
    for metric,value in [('median_ns',statistics.median(values)),('max_ns',max(values))]:add('joint completion',run,arm,cell=cell,metric=metric,value=value,detail='observer excluded from price'if run==observed else 'whole SQLite pair; selection outside timed work')
   if run!=observed and arm=='compiled':
    for baseline in ['native','unchanged','eager']:
     mixed=sorted((r for r in pairs if r['cell']=='per-process'),key=lambda r:int(r['block']))
     uniform=sorted((r for r in pairs if r['cell']==baseline),key=lambda r:int(r['block']))
     ratios=[int(a['makespan_ns'])/int(b['makespan_ns'])for a,b in zip(mixed,uniform)];low,high=interval(ratios)
     gain=100*(1-statistics.median(int(r['makespan_ns'])for r in mixed)/statistics.median(int(r['makespan_ns'])for r in uniform))
     add('mixed comparison',run,arm,cell='per-process',baseline=baseline,metric='paired_ratio_median',value=statistics.median(ratios),low=low,high=high,detail=f'median completion gain {gain:.4f}%; 32 matched blocks; 95% paired bootstrap interval')
 with tempfile.TemporaryDirectory(prefix='rt-process-receipts-')as directory:
  _,metrics=collect(raw/observed,Path(directory))
  counts=list(csv.DictReader((Path(directory)/'task-counts.csv').open()))
  workers={r['pid']:r['group']for group in range(2)for r in table(raw/observed,'compiled',f'applications-{group}.csv')}
  add('summary',metric='observed_worker_entries',value=sum(int(r['calls'])for r in counts if r['pid']in workers))
  for row in counts:
   if row['pid']in workers:add('observed entry',observed,'compiled',workers[row['pid']],metric=row['function']+':version'+row['version'],value=row['calls'],detail='actual selected process TID/TGID entry; removable counters')
  add('summary',metric='observed_compiled_entries',value=metrics['positive_compiled_calls'])
 for metric,value in [('kvm_boots',6),('checked_queries',all_queries),('compatibility_checks',all_checks),('minimum_overlap_ns',minimum_overlap),('new_linked_names',0)]:add('summary',metric=metric,value=value)
 destination.parent.mkdir(parents=True,exist_ok=True)
 with destination.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,list(output[0]),lineterminator='\n');writer.writeheader();writer.writerows(output)
 assert destination.stat().st_size<1_000_000
 print(json.dumps(dict(queries=all_queries,checks=all_checks,minimum_overlap_ns=minimum_overlap)))

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--csv',type=Path,required=True);args=parser.parse_args();report(args.raw,args.csv)
