#!/usr/bin/env python3
"""One CSV for time-source admission, publication and ordinary-clock checks."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.batch import check_named

def read(path):return gzip.decompress(path.read_bytes())
def report(raw,destination):
 output=[]
 def add(kind,function='',run='',metric='',value='',detail=''):
  output.append(dict(kind=kind,function=function,run=run,metric=metric,value=value,detail=detail))
 names=set()
 for row in json.loads(read(raw/'pipeline/independent-verified.json.gz')):
  verdict=row['verdict'];assert verdict['admitted']and verdict['stock_verifier_attempted']and verdict['rc']==0
  names.add(row['function']);add('admission',row['function'],'source','load_instructions',verdict['load_instructions'],f"verified global functions {verdict['global_functions']}")
 assert names=={'clock_t_to_jiffies','jiffies_to_clock_t','jiffies_64_to_clock_t','nsec_to_clock_t'}
 prepared=json.loads(read(raw/'pipeline/prepared.json.gz'));ready={r['function']for r in prepared if r['status']=='emitted'}
 assert len(ready)==3
 for row in prepared:add('entry',row['function'],'source','prepared',int(row['status']=='emitted'),row.get('reason',''))
 windows=0;calls=0
 for run in ['run','batches']:
  root=raw/run;commands=[json.loads(line)for line in read(root/'named-commands.jsonl.gz').splitlines()]
  for arm in ['native','compiled']:check_named(root,arm,commands if arm=='compiled'else[])
  replies=[json.loads(line)for line in read(root/'compiled/command-replies.jsonl.gz').splitlines()]
  assert all(r['errno']==0 for r in replies)
  for index,row in enumerate(replies):add('publication',run=run,metric='active_after_command_'+str(index),value=len(row['active']),detail=','.join(row['active']))
  if run=='batches':assert [len(r['active'])for r in replies]==[2,3,0,3,2,0]
  statuses=list(csv.DictReader(read(root/'compiled/workload-status.csv.gz').decode().splitlines()));windows+=len(statuses)
  for arm in ['native','compiled']:
   count=1 if arm=='native'else len(statuses)
   for index in range(count):assert read(root/arm/f'workload-{index}.log.gz').strip()==b'24 process-clock comparisons pass'
   add('clock checks',run=run,metric=arm+'_comparisons',value=count*24)
  counts=list(csv.DictReader(read(root/'compiled/call-counts.csv.gz').decode().splitlines()))
  for name in sorted(ready):
   hits=sum(int(r['calls'])for r in counts if r['function']==name);calls+=hits;add('observation',name,run,'sampled_calls',hits,'ordinary syscalls/proc reads; no direct component test calls')
 for metric,value in [('admitted_source_functions',4),('bound_entry_names',3),('entry_refusals',1),('publication_batches',2),('compiled_native_equal_windows',windows),('clock_comparisons',(windows+2)*24),('observed_component_calls',calls),('kvm_boots',5)]:add('summary',metric=metric,value=value)
 destination.parent.mkdir(parents=True,exist_ok=True)
 with destination.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,list(output[0]),lineterminator='\n');writer.writeheader();writer.writerows(output)
 assert destination.stat().st_size<1_000_000
 print(dict(admitted=4,bound=3,component_calls=calls,clock_comparisons=(windows+2)*24))

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--csv',type=Path,required=True);args=parser.parse_args();report(args.raw,args.csv)
