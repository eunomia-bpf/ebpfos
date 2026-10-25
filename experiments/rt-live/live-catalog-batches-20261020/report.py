#!/usr/bin/env python3
"""Check catalogue delivery, failed batches and continuous credential traffic."""
import argparse,csv,gzip,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.batch import check_named

def read(path):return gzip.decompress(path.read_bytes())
def report(raw,state_raw,destination):
 rows=[]
 def add(kind,arm='',phase='',function='',metric='',value='',detail=''):
  rows.append(dict(kind=kind,arm=arm,phase=phase,function=function,metric=metric,value=value,detail=detail))
 names={'__x64_sys_'+n for n in ['getuid','geteuid','getgid','getegid']}
 for row in json.loads(read(raw/'pipeline/independent-verified.json.gz')):
  v=row['verdict'];assert row['function']in names and v['admitted']and v['stock_verifier_attempted'];add('source-body admission',function=row['function'],metric='instructions',value=v['load_instructions'])
 root=raw/'confirmed-batch';commands=[json.loads(line)for line in read(root/'named-commands.jsonl.gz').splitlines()]
 for arm in ['native','compiled']:check_named(root,arm,commands if arm=='compiled'else[],True)
 replies=[json.loads(line)for line in read(root/'compiled/command-replies.jsonl.gz').splitlines()]
 assert [len(r['active'])for r in replies]==[2,2,2,4,0,4,2,0]
 assert replies[0]['bindings']==replies[1]['bindings']==replies[2]['bindings']
 for index,reply in enumerate(replies):
  add('publication','compiled',index,metric='active_names',value=len(reply['active']),detail=reply['op']+'; errno '+str(reply['errno']))
 for index,wanted in [(1,'missing_compiled_export'),(2,'entry_check')]:
  failure=next(v for v in replies[index]['functions']if v['function']=='__x64_sys_getegid')
  assert failure['reason']==wanted and failure['errno']==-91
  first=next(v for v in replies[index]['functions']if v['function']=='__x64_sys_getgid');assert not first['applied']and first['reason']=='component_incomplete'
  add('negative batch','compiled',index,failure['function'],failure['stage'],failure['errno'],wanted+'; both earlier UID bindings unchanged; staged GID not published')
 negative=[]
 for path in (root/'compiled').glob('candidate*.verifier.gz'):
  text=read(path).decode();m=re.search(r'processed (\d+) insns',text)
  if "('__x64_sys_getegid')"in text and m and int(m[1])==8:
   attempt=path.with_name(path.name.replace('.verifier.gz','.load-attempts.csv.gz'));loads=list(csv.DictReader(read(attempt).decode().splitlines()));assert loads[-1]['load_rc']=='0';negative.append(path)
 assert len(negative)==1
 add('negative prototype admission','compiled',function='__x64_sys_getegid',metric='stock_load_rc',value=0,detail='8 processed instructions; wrong prototype rejected afterward by cold entry check')
 total_checks=0
 for arm in ['native','compiled']:
  statuses=list(csv.DictReader(read(root/arm/'workload-status.csv.gz').decode().splitlines()));expected=1 if arm=='native'else 9
  assert len(statuses)==expected and all(row['rc']=='0'for row in statuses)
  for i in range(expected):assert read(root/arm/f'workload-{i}.log.gz').strip()==b'1024 distinct credential getter results pass; parent credentials unchanged'
  total_checks+=expected*1028;add('foreground differential',arm,metric='getter_checks',value=expected*1028)
  background=list(csv.DictReader(read(root/arm/'background.log.gz').decode().splitlines()));assert len(background)==18
  for row in background:
   phase=int(row['phase']);rounds=int(row['rounds']);checks=int(row['checks']);assert row['errors']=='0'and checks==rounds*4
   assert (rounds>0)==(arm=='compiled'or phase==0)
   if rounds:assert int(row['end_ns'])>int(row['begin_ns'])
   total_checks+=checks;add('continuous caller',arm,phase,metric='group_'+row['group']+'_checks',value=checks,detail='distinct real/effective/saved credentials; shared phase acknowledged after successful queries')
 counts=list(csv.DictReader(read(root/'compiled/call-counts.csv.gz').decode().splitlines()));calls=0
 for name in sorted(names):
  hits=sum(int(row['calls'])for row in counts if row['function']==name);assert hits>1028;calls+=hits;add('observed entries','compiled',function=name,metric='compiled_calls',value=hits)
 for row in json.loads(read(state_raw/'initial-pipeline/independent-verified.json.gz')):
  v=row['verdict'];add('stateful candidate',function=row['function'],metric='source_body_admitted',value=int(v['admitted']),detail=v.get('verifier_message',''))
  if row['function']=='__x64_sys_umask':assert not v['admitted']and v['verifier_message']=='pointer store: destination is not writable'
 for metric,value in [('successful_name_batches',2),('rejected_catalogues',2),('checked_getter_results',total_checks),('observed_compiled_calls',calls),('new_unique_function_names',0)]:add('summary',metric=metric,value=value)
 destination.parent.mkdir(parents=True,exist_ok=True)
 with destination.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
 print(dict(checks=total_checks,compiled_calls=calls,new_names=0))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--state-raw',type=Path,required=True);p.add_argument('--csv',type=Path,required=True);a=p.parse_args();report(a.raw,a.state_raw,a.csv)
