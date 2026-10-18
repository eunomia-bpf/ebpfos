#!/usr/bin/env python3
"""Extract named-catalog switching evidence, not a separate runtime runner."""
import argparse,collections,csv,gzip,hashlib,io,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def text(run,arm,name):return gzip.decompress((a.raw/run/arm/(name+'.gz')).read_bytes()).decode()
 def table(run,arm,name):return list(csv.DictReader(text(run,arm,name).splitlines()))
 def replies(run,group):return [json.loads(l)for l in text(run,'compiled',f'session-{group}/commands.jsonl').splitlines()]
 def write(name,rows):
  if not rows:return
  with(a.out/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert(a.out/(name+'.csv')).stat().st_size<=1000000
 commands=[];bindings=[];checks=[];refusals=[];arms=[];counts=[];initial=[];diagnostics=[]
 for run in ['task','counter-before','final']:
  for arm in ['native','compiled']:
   assert int(text(run,arm,'launch.rc'))==0;total=0
   for group in range(2):
    for phase in range(4):
     name=f'g{group}-phase-{phase}.csv'if arm=='native'else f'session-{group}/phase-{phase}.csv'
     lines=text(run,arm,name).splitlines();assert len(lines)==92
     for index,line in enumerate(lines):
      kind,got,expected,passed=line.split(',');assert passed=='1';total+=1
      if run=='final':checks.append(dict(run=run,arm=arm,group=group,phase=phase,index=index,kind=kind,result=got,expected=expected,passed=passed))
   arms.append(dict(run=run,arm=arm,workload_checks=total,failed=0,peak_task_exports=31 if arm=='compiled'else 0,workload_windows=8))
  for group in range(2):
   rs=replies(run,group);assert len(rs)==10
   assert all(r['errno']==0 for i,r in enumerate(rs)if i!=4)and rs[4]['errno']==-2
   assert rs[0]['bindings']==rs[6]['bindings']and rs[0]['bindings']!=rs[2]['bindings'];assert rs[2]['bindings']==rs[4]['bindings']==rs[5]['bindings'];assert not rs[8]['bindings']
   assert len(rs[0]['active'])==len(rs[2]['active'])==len(rs[6]['active'])==31
   assert rs[2]['functions'][0]['reason']=='replaced'and rs[5]['functions'][0]['errno']==-91
   for i,r in enumerate(rs):
    commands.append(dict(run=run,group=group,index=i,op=r['op'],errno=r['errno'],active=len(r['active'])if'active'in r else'',pending=r.get('recovery_pending','')))
    for item in r.get('bindings',[]):bindings.append(dict(run=run,group=group,index=i,**item))
    for item in r.get('functions',[]):
     if item['errno']:refusals.append(dict(run=run,scope='task',group=group,index=i,**{k:item[k]for k in ['function','reason','stage','errno']}))
   if run in ['counter-before','final']:
    rows=table(run,'compiled',f'session-{group}/call-counts.csv');keys=collections.Counter((r['function'],r['version'],r['cpu'])for r in rows);duplicates=sum(v-1 for v in keys.values())
    assert duplicates==(4 if run=='counter-before'else 0)
    diagnostics.append(dict(run=run,group=group,rows=len(rows),duplicate_keys=duplicates,reported_sum=sum(int(r['calls'])for r in rows)))
    if run=='final':counts += [dict(group=group,**r)for r in rows]
 for group in range(2):
  rs=replies('before',group);assert rs[2]['functions'][0]['reason']=='already_linked'and rs[3]['errno']==-10
  for line in text('before','compiled',f'session-{group}/phase-1.csv').splitlines():
   kind,got,expected,passed=line.split(',')
   if passed!='1':initial.append(dict(group=group,kind=kind,result=got,expected=expected,reason='pre-extension catalog member ignored; resident policy retained'))
 assert len(initial)==2
 for run,sequence in [('batch-final',[1,2,5,0,5,0]),('global-refusal',[1,2,2,0,2,0])]:
  rs=[json.loads(l)for l in text(run,'compiled','command-replies.jsonl').splitlines()];assert[len(r['active'])for r in rs]==sequence
  for arm in ['native','compiled']:
   summary=json.loads(text(run,arm,'named-summary.json'));assert summary['differential'];arms.append(dict(run=run,arm=arm,workload_checks=summary['workloads'],failed=0,peak_task_exports='',workload_windows=summary['workloads']))
  for i,r in enumerate(rs):
   commands.append(dict(run=run,group='',index=i,op=r['op'],errno=r['errno'],active=len(r['active']),pending=r['recovery_pending']))
   for item in r.get('functions',[]):
    if item['errno']:refusals.append(dict(run=run,scope='global',group='',index=i,**{k:item[k]for k in ['function','reason','stage','errno']}))
  rows=table(run,'compiled','entry-bytes.csv');assert all(r['matched']=='1'for r in rows);write(run+'-entry-bytes',rows)
 assert any(r['reason']=='version_refresh_unsupported'for r in refusals)
 write('arms',arms);write('commands',commands);write('bindings',bindings);write('final-checks',checks);write('refusals',refusals);write('initial-failures',initial);write('counter-readback',diagnostics);write('call-counts',counts)
 names=replies('final',0)[0]['active'];write('per-call-cost',[dict(function=n,observed_calls=sum(int(r['calls'])for r in counts if r['function']==n)if any(r['function']==n for r in counts)else'',median_extra_ns='',p99_extra_ns='',scope='aggregate across loaded copies; includes cold controller calls',reason='counter-only; timing not measured')for n in names])
 sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();ledger=list(csv.DictReader(io.StringIO(subprocess.check_output(['git','show',sha+':experiments/wk-whole-kernel/linked-coverage/functions.csv']).decode())))
 write('headline',[dict(commit=sha,whole_image_union=len(ledger),scheduler=sum(r['scheduler']=='True'for r in ledger),BusyBox=sum(r['BusyBox']=='True'for r in ledger),rt_gain=0,scope='committed WK evidence union; no whole-image KVM batch')])
 print(json.dumps(dict(final_checks=len(checks),sampled_calls=sum(int(r['calls'])for r in counts),whole_image_union=len(ledger),rt_gain=0)),flush=True)
if __name__=='__main__':main()
