#!/usr/bin/env python3
"""Check two verified query batches against separate native Linux."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.batch import check_named

def read(path):return gzip.decompress(path.read_bytes())
def report(raw,selection,outputs,destination):
 rows=[]
 def add(kind,function='',arm='',phase='',metric='',value='',detail=''):
  rows.append(dict(kind=kind,function=function,arm=arm,phase=phase,metric=metric,value=value,detail=detail))
 names={'__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min'}
 original=json.loads(read(selection/'syscall-summary.json.gz'));known=set(json.loads(read(selection/'known-published.json.gz')))
 for row in original:
  if row['function']in names:
   assert row['closure_complete']and row['own_body_admitted']and row['function']in known
   add('WK selection',row['function'],metric='id',value=row['id'],detail='closure-complete source; existing RT name; selects distinct integer-input queries rather than configured ENOSYS bodies')
 for row in json.loads(read(raw/'pipeline/independent-verified.json.gz')):
  assert row['function']in names and row['ready']and row['verdict']['admitted']and row['verdict']['stock_verifier_attempted']
  add('source admission',row['function'],metric='instructions',value=row['verdict']['load_instructions'])
 root=raw/'fixed-batches';commands=[json.loads(line)for line in read(root/'named-commands.jsonl.gz').splitlines()]
 for arm in ['native','compiled']:check_named(root,arm,commands if arm=='compiled'else[])
 replies=[json.loads(line)for line in read(root/'compiled/command-replies.jsonl.gz').splitlines()]
 assert [len(r['active'])for r in replies]==[1,2,0,2,1,0]
 for phase,row in enumerate(replies):add('publication',arm='compiled',phase=phase,metric='active_names',value=len(row['active']),detail=row['op'])
 windows=0;checks=0
 oracle=read(root/'native/workload-0.log.gz')
 for arm in ['native','compiled']:
  statuses=list(csv.DictReader(read(root/arm/'workload-status.csv.gz').decode().splitlines()));assert len(statuses)==(1 if arm=='native'else 7)
  for phase,status in enumerate(statuses):
   assert status['rc']=='0';text=read(root/arm/f'workload-{phase}.log.gz');assert text==oracle
   data=list(csv.DictReader(text.decode().splitlines()));assert len(data)==2
   for group,row in enumerate(data):
    assert int(row['group'])==group and row['errors']=='0'and int(row['calls'])==8322
    checks+=int(row['calls']);add('differential',arm=arm,phase=phase,metric='group_'+str(group)+'_syscalls',value=row['calls'],detail='distinct unprivileged caller; signed low-word policy; five high words and 4096 generated register values; positive and EINVAL results')
   windows+=1
 counts=list(csv.DictReader(read(root/'compiled/call-counts.csv.gz').decode().splitlines()));calls=0
 for name in sorted(names):
  value=sum(int(row['calls'])for row in counts if row['function']==name);minimum=33288 if name.endswith('_max')else 16644;assert value>=minimum
  calls+=value;add('observed entry',name,arm='compiled',metric='calls',value=value,detail='removable counters; ordinary Linux syscall instruction')
 patches=list(csv.DictReader(read(root/'compiled/entry-bytes.csv.gz').decode().splitlines()));assert patches and all(row['matched']=='1'for row in patches)
 add('publication',metric='checked_entry_bytes',value=len(patches))
 refused=json.loads(read(outputs/'pipeline/independent-verified.json.gz'));assert len(refused)==2
 for row in refused:
  assert not row['ready']and row['stage']=='assembly-requirements'and 'CALL64pcrel32'in row['diagnostic']
  add('unavailable source',row['function'],metric='compiled',value=0,detail='checked user-store assembly requires linked register ABI/DF effects; no verifier or execution claim')
 failed=json.loads(read(raw/'batches-command.json.gz'));assert failed['rc']!=0 and 'FileNotFoundError'in failed['stderr']
 add('earlier preparation',metric='execution_credit',value=0,detail='incorrect workload transport path rejected before guest launch; corrected basename in fresh output')
 for metric,value in [('differential_windows',windows),('checked_syscalls',checks),('observed_compiled_calls',calls),('verified_names',2),('new_unique_function_names',0)]:add('summary',metric=metric,value=value)
 destination.parent.mkdir(parents=True,exist_ok=True)
 with destination.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
 print(dict(windows=windows,checks=checks,compiled_calls=calls,new_names=0))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','selection','outputs','csv']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();report(a.raw,a.selection,a.outputs,a.csv)
