#!/usr/bin/env python3
"""Collect the shared named service's actual KVM receipts for lane/WK readback."""
import argparse,csv,gzip,hashlib,io,json
from collections import Counter
from pathlib import Path
TRUE={'1','True','true'}
CSV_LIMIT=1_000_000

def rows(path):
 # A complete command receipt can exceed Python's default 128 KiB field cap.
 # Keep the reader consistent with the existing complete-table size limit.
 csv.field_size_limit(max(csv.field_size_limit(),CSV_LIMIT))
 with path.open()as stream:return list(csv.DictReader(stream))

def write(path,data,columns=None):
 data=list(data);path.parent.mkdir(parents=True,exist_ok=True)
 columns=list(columns or data[0])
 # Named catalogs add outcome details (for example candidate incarnation).
 # Preserve those receipts instead of dropping them or losing the whole run.
 columns+=sorted({key for row in data for key in row}-set(columns))
 with path.open('w')as stream:
  writer=csv.DictWriter(stream,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(data)
 if path.stat().st_size>CSV_LIMIT:raise ValueError('split the complete named evidence table: '+str(path))

def verified_publication(outcomes,name):
 """A resident publication needs an earlier matching cold-preparation receipt."""
 for index,r in enumerate(outcomes):
  if r['function']!=name or str(r['errno'])!='0' or str(r.get('applied'))not in TRUE:continue
  if r['stage']=='current_image_verified':return True
  if r['stage']!='resident' or 'candidate'not in r:continue
  if any(old['function']==name and old.get('candidate')==r['candidate'] and
         old['stage']=='current_image_verified' and old['reason']=='component_incomplete' and
         str(old['errno'])=='-125' and str(old.get('applied'))not in TRUE
         for old in outcomes[:index]):return True
 return False

def checked_tables(directory):
 """Read explicit named-session scope; never relabel it a legacy failure arm."""
 commands=rows(directory/'named-commands.csv')
 if commands and all(r.get('protocol')=='session'for r in commands):
  return checked_session_tables(directory)
 if commands and all(r.get('scope')=='task'for r in commands):
  from runtime.process.task_cohort import checked_tables as checked_tasks
  return checked_tasks(directory)
 functions=rows(directory/'functions.csv');names={r['function']for r in functions}
 counts=Counter();attachments=rows(directory/'sample-attachments.csv')
 observed={r['function']for r in attachments if r['rc']=='0'}
 for r in rows(directory/'call-counts.csv'):
  assert r['function']in observed and r['version']=='1' and int(r['calls'])>=0
  counts[r['function']]+=int(r['calls'])
 for r in functions:
  assert r['execution_hits']==(str(counts[r['function']])if r['function']in observed else'not measured')
 assert len(names)==len(functions) and all(r['linked']in TRUE for r in functions)
 commands=rows(directory/'named-commands.csv');active=set();history=[];largest=set()
 # Expected refusal controls use the exact retained requests and full replies.
 # Older tables without those receipts continue to require command success.
 recorded=any(r.get('request')or r.get('reply')for r in commands)
 if recorded:
  from runtime.link.transactions import check_replies
  assert all(r.get('request')and r.get('reply')for r in commands)
  try:
   check_replies([json.loads(r['request'])for r in commands],
                 [json.loads(r['reply'])for r in commands],require_bindings=True)
  except RuntimeError as error:raise AssertionError(str(error))from error
 outcomes=rows(directory/'named-outcomes.csv')
 for index,command in enumerate(commands):
  assert int(command['command'])==index
  # check_replies above already validates conditional empty-history errno.
  expected=int(command['errno'])if recorded else 0
  assert int(command['errno'])==expected and command['recovery_errno']=='0' and command['recovery_pending']in {'False','false','0'}
  op=command['operation'];before=set(active)
  if int(command['errno']):
   assert all(r['applied']not in TRUE for r in outcomes if int(r['command'])==index)
  elif op=='rollback':assert history;active=history.pop()
  elif op in ['link','link_all','unlink']:
   for outcome in outcomes:
    if int(outcome['command'])!=index or outcome['applied']not in TRUE:continue
    assert outcome['errno']=='0'
    if op=='unlink':assert outcome['function']in active;active.remove(outcome['function'])
    else:active.add(outcome['function'])
   if before!=active:history.append(before)
  else:assert op=='status'
  assert active==set(json.loads(command['active']))
  if len(active)>len(largest):largest=set(active)
 assert largest==names and not active
 # Only full recorded transitions can establish an all-refused session.
 if not names:assert recorded and not rows(directory/'entry-bytes.csv')
 workload=rows(directory/'named-workload.csv');native=[r for r in workload if r['arm']=='native']
 assert len(native)==1 and native[0]['phase']=='0'
 assert len(workload)==len(commands)+2
 assert {(r['arm'],int(r['phase']))for r in workload}=={('native',0)}|{('compiled',i)for i in range(len(commands)+1)}
 assert all(r['rc']=='0' and r['sha256']==native[0]['sha256'] and r['bytes']==native[0]['bytes']for r in workload)
 patches=rows(directory/'entry-bytes.csv');direct=set();restored=set();checks=0
 for row in patches:
  assert row['matched']in TRUE
  if row['function']not in names:continue
  checks+=1;target=int(row['target'])
  if target:
   data=int(row['word0']).to_bytes(8,'little');displacement=int.from_bytes(data[1:5],'little',signed=True)
   assert data[0]==0xe9 and int(row['trace_address'])+5+displacement==target
   assert str(target)==next(r['first_target']for r in functions if r['function']==row['function'])
   direct.add(row['function'])
  else:restored.add(row['function'])
 assert direct==restored==names
 for function in names:
  writes=[r for r in patches if r['function']==function];assert writes[-1]['target']=='0'
  native_bytes={(r['word0'],r['word1'])for r in writes if r['target']=='0'};assert len(native_bytes)==1
  assert verified_publication(outcomes,function)
 return functions,dict(functions=len(names),entry_byte_checks=checks,decoded_nonzero_targets=sum(int(r['target'])>0 for r in patches),controller_errors=0,normal_restored=len(restored),named_workload_windows=len(workload),forced_failure_guests=0)

def checked_session_tables(directory):
 """Check the common pipeline's mixed command/exec session receipts."""
 from runtime.link.transactions import check_replies
 commands=rows(directory/'named-commands.csv')
 requests=[json.loads(r['request'])for r in commands];replies=[json.loads(r['reply'])for r in commands]
 assert [int(r['command'])for r in commands]==list(range(len(commands)))
 receipt=check_replies(requests,replies,require_bindings=True,scope='global')
 assert not receipt['active']
 functions=rows(directory/'functions.csv');names={r['function']for r in functions}
 assert names and len(names)==len(functions)and all(r['linked']in TRUE for r in functions)
 assert max((set(r.get('active',[]))for r in replies),key=len)==names
 workload=rows(directory/'named-workload.csv');native=[r for r in workload if r['arm']=='native']
 assert len(native)==1 and native[0]['rc']=='0'
 actual=[r for r in workload if r['arm']=='compiled'];expected={i for i,r in enumerate(requests)if r['op']=='exec'}
 assert len(actual)==len(expected)and{int(r['command'])for r in actual}==expected
 assert all(r['rc']=='0'and r['bytes']==native[0]['bytes']and r['sha256']==native[0]['sha256']for r in actual)
 patches=rows(directory/'entry-bytes.csv');direct=set();restored=set()
 loaded=rows(directory/'loaded-targets.csv')if(directory/'loaded-targets.csv').exists()else None
 if loaded is not None:
  assert all(r['function']in names and r['load_rc']=='0'and int(r['program_fd'])>0 and int(r['jit_bytes'])>0 for r in loaded)
  assert len({(r['function'],r['dump_prefix'])for r in loaded})==len(loaded)
 for r in patches:
  assert r['matched']in TRUE
  if r['function']not in names:continue
  target=int(r['target'])
  if target:
   word=int(r['word0']).to_bytes(8,'little');offset=int.from_bytes(word[1:5],'little',signed=True)
   assert word[0]==0xe9 and int(r['trace_address'])+5+offset==target
   if loaded is None:
    assert str(target)==next(f['first_target']for f in functions if f['function']==r['function'])
   else:
    matches=[v for v in loaded if v['function']==r['function']and v['dump_prefix']==r['dump_prefix']]
    assert len(matches)==1 and matches[0]['target']==str(target)
   direct.add(r['function'])
  else:restored.add(r['function'])
 assert direct==restored==names
 counts=Counter();observed={r['function']for r in rows(directory/'sample-attachments.csv')if r['rc']=='0'}
 for r in rows(directory/'call-counts.csv'):
  assert r['function']in observed and r['version']=='1'and int(r['calls'])>=0
  counts[r['function']]+=int(r['calls'])
 for f in functions:
  name=f['function'];assert f['execution_hits']==(str(counts[name])if name in observed else'not measured')
  writes=[r for r in patches if r['function']==name];assert writes[-1]['target']=='0'
  assert f['first_target']==next(r['target']for r in writes if int(r['target']))
  assert len({(r['word0'],r['word1'])for r in writes if r['target']=='0'})==1
  assert any(o.get('applied')and o['errno']==0 and o['function']==name and o['stage']=='current_image_verified'for r in replies for o in r.get('functions',[]))
 return functions,dict(functions=len(names),entry_byte_checks=len(patches),decoded_nonzero_targets=sum(int(r['target'])>0 for r in patches),controller_errors=0,normal_restored=len(names),named_workload_windows=len(workload),forced_failure_guests=0)

def collect_session(run,ready,directory):
 """Extract a completed runtime.link.pipeline global session, including exec jobs."""
 directory.mkdir(parents=True,exist_ok=True)
 def read(path):return gzip.decompress(path.read_bytes())
 for arm in ['native','compiled']:assert read(run/arm/'launch.rc.gz').strip()==b'0'
 assert read(run/'compiled/session-0/rc.gz').strip()==b'0'
 requests=[json.loads(s)for s in read(run/'session-0-requests.jsonl.gz').splitlines()]
 replies=[json.loads(s)for s in read(run/'compiled/session-0/commands.jsonl.gz').splitlines()]
 assert len(requests)==len(replies)
 write(directory/'named-commands.csv',[dict(command=i,protocol='session',operation=q['op'],request=json.dumps(q),reply=json.dumps(r))for i,(q,r)in enumerate(zip(requests,replies))])
 write(directory/'named-outcomes.csv',[dict(command=i,**o)for i,r in enumerate(replies)for o in r.get('functions',[])])
 native=read(run/'native/native.txt.gz');workload=[dict(arm='native',command='',rc=0,bytes=len(native),sha256=hashlib.sha256(native).hexdigest())]
 for i,(q,r)in enumerate(zip(requests,replies)):
  if q['op']!='exec':continue
  body=read(run/'compiled'/(q['stdout'].removeprefix('/output/')+'.gz'))
  workload.append(dict(arm='compiled',command=i,rc=r['errno'],bytes=len(body),sha256=hashlib.sha256(body).hexdigest()))
 write(directory/'named-workload.csv',workload)
 base=run/'compiled/session-0'
 for name in ['entry-bytes','call-counts','sample-attachments']:
  data=list(csv.DictReader(io.StringIO(read(base/(name+'.csv.gz')).decode())))
  write(directory/(name+'.csv'),data)
 observed={r['function']for r in rows(directory/'sample-attachments.csv')if r['rc']=='0'};hits=Counter()
 for r in rows(directory/'call-counts.csv'):hits[r['function']]+=int(r['calls'])
 largest=max((set(r.get('active',[]))for r in replies),key=len);catalog={r['function']:r for r in json.loads(ready.read_text())};patches=rows(directory/'entry-bytes.csv')
 functions=[]
 for name in sorted(largest):
  first=next(r for r in patches if r['function']==name and int(r['target']))
  functions.append(dict(function=name,module=catalog[name]['module'],linked=1,first_target=first['target'],trace_address=first['trace_address'],jit_version=1,execution_hits=hits[name]if name in observed else'not measured',per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns=''))
 write(directory/'functions.csv',functions,['function','module','linked','first_target','trace_address','jit_version','execution_hits','per_function_differential','per_call_median_ns','per_call_tail_ns'])
 # A new catalog offer can load another copy of the same function. Bind
 # its entry readback to that copy's actual successful loader/export record;
 # the first copy's address cannot describe subsequent publications.
 targets={name:{r['target']for r in patches if r['function']==name and int(r['target'])}for name in largest}
 if any(len(values)>1 for values in targets.values()):
  loaded=[]
  for name,prefix in sorted({(r['function'],r['dump_prefix'])for r in patches if r['function']in largest and int(r['target'])}):
   stem=Path(prefix).name
   exports=list(csv.DictReader(io.StringIO(read(base/(stem+'.exports.csv.gz')).decode())))
   attempts=list(csv.DictReader(io.StringIO(read(base/(stem+'.load-attempts.csv.gz')).decode())))
   export=[r for r in exports if r['function']==name];assert len(export)==1
   attempt=attempts[-1];assert attempt['load_rc']=='0'
   loaded.append(dict(function=name,dump_prefix=prefix,target=export[0]['address'],
                      btf_id=export[0]['btf_id'],jit_bytes=export[0]['jit_bytes'],
                      load_rc=attempt['load_rc'],program_fd=attempt['program_fd']))
  write(directory/'loaded-targets.csv',loaded)
 checked=checked_session_tables(directory);write(directory/'readback.csv',[dict(metric=k,value=v)for k,v in checked[1].items()])
 return checked

def collect(run,ready,directory):
 directory.mkdir(parents=True,exist_ok=True)
 def read(arm,name):return gzip.decompress((run/arm/(name+'.gz')).read_bytes())
 def table(arm,name):return list(csv.DictReader(io.StringIO(read(arm,name).decode())))
 for arm in ['native','compiled']:assert int(read(arm,'controller.rc'))==0
 replies=[json.loads(line)for line in read('compiled','command-replies.jsonl').splitlines()]
 command_source=run/'named-commands.jsonl.gz'
 requests=[json.loads(line)for line in gzip.decompress(command_source.read_bytes()).splitlines()]if command_source.exists()else None
 if requests is not None:assert len(requests)==len(replies)
 write(directory/'named-commands.csv',[dict(command=i,operation=r['op'],errno=r['errno'],recovery_errno=r['recovery_errno'],recovery_pending=r['recovery_pending'],partial=r['partial'],active=json.dumps(r['active']),
     **(dict(request=json.dumps(requests[i]),reply=json.dumps(r))if requests is not None else{}))for i,r in enumerate(replies)])
 write(directory/'named-outcomes.csv',[dict(command=i,**r)for i,reply in enumerate(replies)for r in reply['functions']],['command','function','reason','stage','errno','applied'])
 workload=[]
 for arm in ['native','compiled']:
  for r in table(arm,'workload-status.csv'):
   data=read(arm,'workload-'+r['phase']+'.log');workload.append(dict(arm=arm,phase=r['phase'],rc=r['rc'],bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 write(directory/'named-workload.csv',workload)
 patches=table('compiled','entry-bytes.csv');write(directory/'entry-bytes.csv',patches,
     csv.DictReader(io.StringIO(read('compiled','entry-bytes.csv').decode())).fieldnames)
 # Probe-free batches intentionally export neither observer table. Keep
 # their costs/calls unmeasured; a partially exported observer still fails.
 observed_files=[run/'compiled'/(name+'.gz')for name in ['call-counts.csv','sample-attachments.csv']]
 if any(path.exists()for path in observed_files):
  counts=table('compiled','call-counts.csv');attachments=table('compiled','sample-attachments.csv')
 else:counts=[];attachments=[]
 write(directory/'call-counts.csv',counts,['function','version','cpu','calls'])
 write(directory/'sample-attachments.csv',attachments,['function','version','slot','rc'])
 observed={r['function']for r in attachments if r['rc']=='0'};hits=Counter()
 for row in counts:
  assert row['function']in observed and row['version']=='1' and int(row['calls'])>=0
  hits[row['function']]+=int(row['calls'])
 largest=max((set(reply['active'])for reply in replies),key=len);catalog={r['function']:r for r in json.loads(ready.read_text())}
 functions=[]
 for name in sorted(largest):
  first=next(r for r in patches if r['function']==name and int(r['target']))
  functions.append(dict(function=name,module=catalog[name]['module'],linked=1,first_target=first['target'],trace_address=first['trace_address'],jit_version=1,execution_hits=hits[name]if name in observed else'not measured',per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns=''))
 write(directory/'functions.csv',functions,['function','module','linked','first_target','trace_address','jit_version','execution_hits','per_function_differential','per_call_median_ns','per_call_tail_ns'])
 # Preserve all preparation/load/context refusals; they are not bindings.
 write(directory/'refusals.csv',[r for r in replies[0]['functions']if r['errno']],['function','reason','stage','errno','applied'])
 checked=checked_tables(directory);write(directory/'readback.csv',[dict(metric=k,value=v)for k,v in checked[1].items()])
 return checked

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['run','ready','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();functions,metrics=collect(a.run,a.ready,a.out);print(json.dumps(metrics))
if __name__=='__main__':main()
