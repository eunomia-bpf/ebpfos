#!/usr/bin/env python3
"""Extract scoped framework-port receipts; never infer unobserved execution."""
import argparse,csv,gzip,json,io,collections,hashlib,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def text(run,arm,file):return gzip.decompress((a.raw/run/arm/(file+'.gz')).read_bytes()).decode()
 def write(name,rows):
  if not rows:return
  with(a.out/(name+'.csv')).open('w')as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
  assert(a.out/(name+'.csv')).stat().st_size<=1000000
 arms=[];checks=[];commands=[];refusals=[];calls=[];diff=[]
 for run in ['task-final','task-observed-final']:
  comparisons=json.loads(gzip.decompress((a.raw/run/'differential.json.gz').read_bytes()));assert len(comparisons)==8 and all(r['equal']for r in comparisons)
  for arm in ['native','compiled']:
   assert int(text(run,arm,'launch.rc'))==0;total=0
   for group in range(2):
    if arm=='compiled':
     assert int(text(run,arm,f'session-{group}/rc'))==0
     reply=[json.loads(s)for s in text(run,arm,f'session-{group}/commands.jsonl').splitlines()];assert len(reply)==8
     assert[len(r['active'])for r in reply if'active'in r]==[31,30,31,0]
     for index,r in enumerate(reply):
      assert r['errno']==0
      commands.append(dict(run=run,group=group,index=index,op=r['op'],errno=r['errno'],active=len(r.get('active',[]))if'active'in r else'',pending=r.get('recovery_pending','')))
      for outcome in r.get('functions',[]):
       if outcome['errno']:refusals.append(dict(run=run,scope='task',group=group,**{k:outcome[k]for k in ['function','reason','stage','errno']}))
    for phase in range(4):
     file=f'g{group}-phase-{phase}.csv'if arm=='native'else f'session-{group}/phase-{phase}.csv'
     lines=text(run,arm,file).splitlines();assert len(lines)==92
     for index,line in enumerate(lines):
      kind,got,expected,passed=line.split(',');assert passed=='1';total+=1
      checks.append(dict(run=run,arm=arm,group=group,phase=phase,index=index,kind=kind,result=got,expected=expected,passed=passed))
   arms.append(dict(run=run,arm=arm,workload_checks=total,failed=0,linked_exports_per_group=31 if arm=='compiled'else 0,loaded_graphs='',declared_differentials=len(comparisons)))
  if run.endswith('observed-final'):
   for group in range(2):
    rows=list(csv.DictReader(text(run,'compiled',f'session-{group}/call-counts.csv').splitlines()));assert sum(int(r['calls'])for r in rows)==11
    for row in rows:calls.append(dict(run=run,group=group,**row))
    attachments=list(csv.DictReader(text(run,'compiled',f'session-{group}/sample-attachments.csv').splitlines()));assert len(attachments)==4 and all(r['rc']=='0'for r in attachments)
  for item in comparisons:diff.append(dict(run=run,**item))
 for arm in ['native','compiled']:
  summary=list(csv.DictReader(text('file-regression',arm,'summary.csv').splitlines()))[0];assert int(summary['errors'])==0
  total=0
  for group in range(2):
   rows=list(csv.DictReader(text('file-regression',arm,f'group{group}.checks.csv').splitlines()));assert all(r['pass']=='1'for r in rows);total+=len(rows)
  arms.append(dict(run='file-regression',arm=arm,workload_checks=total,failed=0,linked_exports_per_group=summary['derived_exports'],loaded_graphs=summary['loaded_graphs'],declared_differentials=2))
 for group in range(2):
  rows=[list(csv.DictReader(text('file-regression',arm,f'group{group}.checks.csv').splitlines()))for arm in ['native','compiled']];assert rows[0]==rows[1]
  diff.append(dict(run='file-regression',native=f'group{group}.checks.csv',compiled=f'group{group}.checks.csv',equal=True,native_sha256=hashlib.sha256(json.dumps(rows[0]).encode()).hexdigest(),compiled_sha256=hashlib.sha256(json.dumps(rows[1]).encode()).hexdigest()))
 for arm in ['native','compiled']:
  summary=json.loads(text('batch',arm,'named-summary.json'));assert summary['differential']
  arms.append(dict(run='batch',arm=arm,workload_checks=summary['workloads'],failed=0,linked_exports_per_group=max(map(len,summary['active']),default=0),loaded_graphs='',declared_differentials=summary['workloads']))
 replies=[json.loads(s)for s in text('batch','compiled','command-replies.jsonl').splitlines()];assert[len(r['active'])for r in replies]==[5,0,5,0]
 for index,r in enumerate(replies):
  commands.append(dict(run='batch',group='',index=index,op=r['op'],errno=r['errno'],active=len(r['active']),pending=r['recovery_pending']))
  for outcome in r.get('functions',[]):
   if outcome['errno']:refusals.append(dict(run='batch',scope='global',group='',**{k:outcome[k]for k in ['function','reason','stage','errno']}))
 entries=list(csv.DictReader(text('batch','compiled','entry-bytes.csv').splitlines()));assert entries and all(r['matched']=='1'for r in entries);write('global-entry-bytes',entries)
 write('arms',arms);write('checks',checks);write('commands',commands);write('refusals',refusals);write('call-counts',calls);write('differential',diff)
 names=sorted(set(replies[0]['active'])|set(json.loads(text('task-final','compiled','session-0/commands.jsonl').splitlines()[0])['active']));write('sampled-cost',[dict(function=n,calls=sum(int(r['calls'])for r in calls if r['function']==n)if any(r['function']==n for r in calls)else '',median_extra_ns='',p99_extra_ns='',reason='counter-only; no timing study')for n in names])
 before=[]
 for group in range(2):
  for phase in range(4):
   for line in text('task','compiled',f'session-{group}/phase-{phase}.csv').splitlines():
    kind,got,expected,passed=line.split(',')
    if passed!='1':before.append(dict(run='task',group=group,phase=phase,kind=kind,result=got,expected=expected,reason='fixture requested writable mapping; retained eager version specializes read-only shared mappings'))
 assert len(before)==2
 write('initial-failures',before)
 write('initial-observer-failure',[dict(run='task-observed',group=g,controller_rc=int(text('task-observed','compiled',f'session-{g}/rc')),reason='invalid sample plan; result_bits and scalar_differential absent; observer refused before target publication')for g in range(2)])
 sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();payload=subprocess.check_output(['git','show',sha+':experiments/wk-whole-kernel/linked-coverage/functions.csv']);ledger=list(csv.DictReader(io.StringIO(payload.decode())))
 write('headline',[dict(source_commit=sha,whole_image_union=len(ledger),scheduler=sum(r['scheduler']=='True'for r in ledger),BusyBox=sum(r['BusyBox']=='True'for r in ledger),rt_gain=0,scope='committed WK evidence union; no whole-image execution in this run')])
 write('compatibility',[dict(obligation=k,check=v,limit=l)for k,v,l in [
 ('representation','same image, unchanged source layout; shared inode/alias readbacks','bounded fixture, no layout migration'),
 ('synchronization and lock order','both groups use the same flock; no second shared lock; byte regions separately owned','not a proof for every kernel writer'),
 ('ownership and lifetimes','one private task-view owner per controller; alias descriptors live through checks; shared loader full fork regression','no remote owner transfer or abrupt-death recovery'),
 ('callbacks','existing kernel syscall callers only; exec descendants inherit selected task view','worker/IRQ propagation remains open'),
 ('in-flight calls','exec drains descendants before switch; old regression checks selected blocked frames and retained graphs','physical code retirement not demonstrated'),
 ('migration','data layout unchanged','two-layout migration remains open'),
 ('rollback','31 to30 to31 to native; common file checks equal to native after each step','code rollback does not invert arbitrary application effects')]])
 print(json.dumps(dict(final_arms=len(arms),task_checks=len(checks),initial_failed_checks=len(before),sampled_calls=sum(int(r['calls'])for r in calls),global_entry_checks=len(entries),whole_image_union=len(ledger))),flush=True)
if __name__=='__main__':main()
