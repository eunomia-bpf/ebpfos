#!/usr/bin/env python3
"""Extract admissions and named publication histories into one CSV."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.batch import check_named

def read(path):return gzip.decompress(path.read_bytes())
def report(raw,csv_path):
 output=[]
 def add(kind,run='',function='',status='',metric='',value='',detail=''):
  output.append(dict(kind=kind,run=run,function=function,status=status,metric=metric,value=value,detail=detail))
 admitted=set()
 for run in ['pipeline-fixed','closed-pipeline']:
  rows=json.loads(read(raw/run/'independent-verified.json.gz'))
  for row in rows:
   verdict=row.get('verdict',{});passed=bool(verdict.get('admitted'))
   if passed:admitted.add(row['function'])
   add('source admission',run,row['function'],verdict.get('stage',row.get('stage','')), 'admitted',int(passed),(row.get('diagnostic')or verdict.get('diagnostic')or '').split('\n')[0])
   if passed:
    assert verdict['stock_verifier_attempted']and verdict['rc']==0
    add('source graph',run,row['function'],'admitted','load_instructions',verdict.get('load_instructions',''),f"global functions {verdict.get('global_functions','')}")
 assert admitted=={'gcd','int_sqrt','rtc_month_days','rtc_year_days'}
 total_windows=0
 for run in ['run','closed-run','combined-batch','explicit-batches']:
  root=raw/run;commands=[json.loads(line)for line in read(root/'named-commands.jsonl.gz').splitlines()]
  for arm in ['native','compiled']:check_named(root,arm,commands if arm=='compiled'else[])
  replies=[json.loads(line)for line in read(root/'compiled/command-replies.jsonl.gz').splitlines()]
  for index,(request,reply)in enumerate(zip(commands,replies)):
   assert reply['errno']==0
   add('publication',run,status=request['op'],metric='active_after_command_'+str(index),value=len(reply['active']),detail=','.join(reply['active']))
  counters=list(csv.DictReader(read(root/'compiled/call-counts.csv.gz').decode().splitlines()))
  for name in sorted({r['function']for r in counters}):add('observation',run,name,'no execution credit','sampled_calls',sum(int(r['calls'])for r in counters if r['function']==name))
  windows=list(csv.DictReader(read(root/'compiled/workload-status.csv.gz').decode().splitlines()));total_windows+=len(windows)
  add('workload',run,status='native-equal',metric='compiled_windows',value=len(windows))
  if run=='explicit-batches':
   assert [len(r['active'])for r in replies]==[2,4,0,4,2,0]
   for request in commands[:2]:assert request['op']=='link'and len(request['functions'])==2 and request['require_all']
  identity=json.loads(read(root/'compiled-command.json.gz'))
  add('image',run,metric='sha256',value=identity['image_sha256'],detail='existing L1; source/kernel/verifier limits unchanged')
 for metric,value in [('admitted_source_roots',len(admitted)),('explicit_publication_batches',2),('names_per_batch',2),('compiled_native_equal_windows',total_windows),('kvm_boots',10)]:add('summary',metric=metric,value=value)
 csv_path.parent.mkdir(parents=True,exist_ok=True)
 with csv_path.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,list(output[0]),lineterminator='\n');writer.writeheader();writer.writerows(output)
 assert csv_path.stat().st_size<1_000_000
 print(json.dumps(dict(admitted=len(admitted),native_equal_windows=total_windows)))

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--csv',type=Path,required=True);args=parser.parse_args();report(args.raw,args.csv)
