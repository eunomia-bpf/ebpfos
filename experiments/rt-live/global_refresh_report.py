#!/usr/bin/env python3
"""Read shared-command global refresh receipts; no experiment-specific runner."""
import argparse,csv,gzip,json,collections,subprocess,io
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def text(run,arm,name):return gzip.decompress((a.raw/run/arm/(name+'.gz')).read_bytes()).decode()
 def table(run,arm,name):return list(csv.DictReader(text(run,arm,name).splitlines()))
 def write(name,rows):
  if not rows:return
  with(a.out/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert(a.out/(name+'.csv')).stat().st_size<1000000
 arms=[];commands=[];bindings=[];refusals=[];checks=[];restages=[];patches=[]
 for run in ['ordinary-final','observed-final']:
  rs=[json.loads(line)for line in text(run,'compiled','command-replies.jsonl').splitlines()];assert len(rs)==14
  maxname='__x64_sys_sched_get_priority_max';minname='__x64_sys_sched_get_priority_min'
  expected_max=[1,2,3,4,0,5,0,4,4,4,3,2,1,0];expected_min=[1,2,3,4,4,4,4,4,4,4,3,2,1,0]
  for index,r in enumerate(rs):
   selected={b['function']:b['candidate']for b in r['bindings']};assert selected.get(maxname,0)==expected_max[index]and selected.get(minname,0)==expected_min[index]
   assert r['errno']==(-2 if index==9 else 0)and not r['recovery_pending'];commands.append(dict(run=run,group='',index=index,op=r['op'],errno=r['errno'],active=len(r['active']),recovery=r['recovery_errno']))
   for b in r['bindings']:bindings.append(dict(run=run,index=index,**b))
   for o in r['functions']:
    if o['errno']:refusals.append(dict(run=run,index=index,function=o['function'],reason=o['reason'],stage=o['stage'],errno=o['errno']))
  for arm in ['native','compiled']:
   status=table(run,arm,'workload-status.csv');assert all(r['rc']=='0'for r in status);total=0
   reference=text(run,'native','workload-0.log')
   for window in range(len(status)):
    content=text(run,arm,f'workload-{window}.log');assert content==reference
    rows=list(csv.reader(line for line in content.splitlines()if line.count(',')==3));assert len(rows)==19
    for index,(kind,got,expected,passed)in enumerate(rows):assert passed=='1';checks.append(dict(run=run,arm=arm,window=window,index=index,kind=kind,result=got,expected=expected,passed=passed));total+=1
   arms.append(dict(run=run,arm=arm,windows=len(status),checks=total,failed=0))
  rows=table(run,'compiled','entry-bytes.csv');assert all(r['matched']=='1'for r in rows)
  for name,minimum in [(maxname,5),(minname,4)]:assert len({r['target']for r in rows if r['function']==name and r['version']!='0'})>=minimum
  patches += [dict(run=run,**row)for row in rows]
  rows=table(run,'compiled','link-journal.csv');rows=[r for r in rows if r['step'].startswith('recover-')and r['step'].endswith('-prepare')];assert len(rows)==4 and all(r['result']=='0'for r in rows);restages += [dict(run=run,**r)for r in rows]
 run='conflict-final';primary=[json.loads(s)for s in text(run,'compiled','session-1/commands.jsonl').splitlines()];owner=[json.loads(s)for s in text(run,'compiled','session-0/commands.jsonl').splitlines()]
 assert primary[2]['errno']==-22 and primary[2]['recovery_errno']==0 and primary[2]['bindings']==primary[0]['bindings']==primary[4]['bindings']
 assert len(primary[7]['active'])==3 and len(primary[9]['active'])==2 and not primary[10]['active']
 for group,replies in enumerate([owner,primary]):
  assert int(text(run,'compiled',f'session-{group}/rc'))==0
  for index,r in enumerate(replies):
   commands.append(dict(run=run,group=group,index=index,op=r['op'],errno=r['errno'],active=len(r['active'])if'active'in r else'',recovery=r.get('recovery_errno','')))
   for o in r.get('functions',[]):
    if o['errno']:refusals.append(dict(run=run,index=index,function=o['function'],reason=o['reason'],stage=o['stage'],errno=o['errno']))
  rows=table(run,'compiled',f'session-{group}/entry-bytes.csv');assert all(r['matched']=='1'for r in rows);patches += [dict(run=run+'-group'+str(group),**r)for r in rows]
 for arm in ['native','compiled']:
  for name in ['probe.csv','probe-new.csv']:
   assert text(run,arm,name)==text(run,'native',name)
   rows=list(csv.reader(text(run,arm,name).splitlines()));assert len(rows)==19 and all(r[-1]=='1'for r in rows)
  arms.append(dict(run=run,arm=arm,windows=2,checks=38,failed=0))
 run='conflict-clean'
 for group in range(2):
  assert int(text(run,'compiled',f'session-{group}/rc'))==0
  rows=table(run,'compiled',f'session-{group}/entry-bytes.csv');assert all(r['matched']=='1'for r in rows);patches += [dict(run=run+'-group'+str(group),**r)for r in rows]
 rs=[json.loads(s)for s in text(run,'compiled','session-1/commands.jsonl').splitlines()];assert rs[2]['errno']==-22 and rs[2]['bindings']==rs[0]['bindings']and not rs[-1]['active']
 for arm in ['native','compiled']:
  assert text(run,arm,'probe.csv')==text(run,'native','probe.csv')
  rows=list(csv.reader(text(run,arm,'probe.csv').splitlines()));assert len(rows)==19 and all(r[-1]=='1'for r in rows);arms.append(dict(run=run,arm=arm,windows=1,checks=19,failed=0))
 counts=table('observed-final','compiled','call-counts.csv');assert len(counts)==20 and len({(r['function'],r['version'],r['cpu'])for r in counts})==20
 summed=collections.Counter()
 for r in counts:summed[r['function']]+=int(r['calls'])
 assert len(summed)==5 and all(c>0 for c in summed.values());write('call-counts',counts)
 write('per-call-cost',[dict(function=n,calls=c,median_extra_ns='',p99_extra_ns='',scope='aggregate across loaded copies; includes cold-controller calls',reason='counter-only; no timing study')for n,c in sorted(summed.items())])
 bad=table('conflict','compiled','session-1/entry-bytes.csv');bad=[r for r in bad if r['matched']!='1'];assert len(bad)==1;write('initial-conflict-readback',bad)
 write('arms',arms);write('commands',commands);write('bindings',bindings);write('refusals',refusals);write('checks',checks);write('rollback-restages',restages);write('entry-bytes',patches)
 if not(a.out/'headline.csv').exists():
  sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();ledger=list(csv.DictReader(io.StringIO(subprocess.check_output(['git','show',sha+':experiments/wk-whole-kernel/linked-coverage/functions.csv']).decode())))
  write('headline',[dict(commit=sha,whole_image_union=len(ledger),scheduler=sum(r['scheduler']=='True'for r in ledger),BusyBox=sum(r['BusyBox']=='True'for r in ledger),rt_gain=0,scope='committed WK evidence union; not one simultaneous activation')])
 headline=list(csv.DictReader((a.out/'headline.csv').open()))[0]
 print(json.dumps(dict(workload_checks=sum(r['checks']for r in arms),entry_checks=len(patches),sampled_calls=sum(summed.values()),whole_image_union=int(headline['whole_image_union']),rt_gain=0)))
if __name__=='__main__':main()
