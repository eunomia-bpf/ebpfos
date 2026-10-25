#!/usr/bin/env python3
"""Extract shared-command recovery receipts; no alternate runtime runner."""
import argparse,csv,gzip,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from runtime.link.pipeline import check_plan
from runtime.link.batch import check_named

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(run,arm,name):return gzip.decompress((a.raw/run/arm/(name+'.gz')).read_bytes()).decode()
 def write(name,rows):
  with(a.out/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert(a.out/(name+'.csv')).stat().st_size<1000000
 plan=json.loads(gzip.decompress((a.raw/'run/plan.json.gz').read_bytes()));check_plan(plan,a.raw/'run')
 checks=[];arms=[];commands=[];bindings=[];transport=[];refusals=[];recoveries=[]
 for arm in ['native','compiled']:
  total=0
  for g in range(2):
   for phase in range(7):
    name=f'g{g}-phase-{phase}.csv'if arm=='native'else f'session-{g}/phase-{phase}.csv'
    body=read('run',arm,name);assert body==read('run','native',f'g{g}-phase-{phase}.csv');rows=list(csv.reader(body.splitlines()));assert len(rows)==92
    for index,(kind,got,expected,passed)in enumerate(rows):assert passed=='1';checks.append(dict(run='task',arm=arm,group=g,phase=phase,index=index,kind=kind,result=got,expected=expected,passed=passed));total+=1
  arms.append(dict(run='task',arm=arm,windows=14,checks=total,failed=0))
 for g in range(2):
  rs=[json.loads(s)for s in read('run','compiled',f'session-{g}/commands.jsonl').splitlines()];assert len(rs)==27
  receipt=json.loads(gzip.decompress((a.raw/'run'/f'session-{g}-transactions.json.gz').read_bytes()));assert receipt['pending_recoveries']==3 and receipt['history_depth']==0 and not receipt['active']
  for i,r in enumerate(rs):
   commands.append(dict(group=g,index=i,op=r['op'],errno=r['errno'],pending=r.get('recovery_pending',''),known=r.get('selection_known',''),recovered=r.get('recovered_pending',''),history=r.get('history_depth',''),active=len(r.get('active',[]))if'active'in r else''))
   for b in r.get('bindings',[]):bindings.append(dict(group=g,index=i,**b))
   if r['errno']:refusals.append(dict(group=g,index=i,op=r['op'],errno=r['errno'],reason=r.get('reason','')))
   if r.get('recovered_pending'):recoveries.append(dict(group=g,index=i,history=r['history_depth'],active=len(r['active']),bindings_match_initial=r['bindings']==rs[0]['bindings']))
  for failed in [2,10,13,16,19]:assert rs[failed]['errno']==-1 and rs[failed]['recovery_pending']and not rs[failed]['selection_known']
  for blocked in [4,5,12,18]:assert rs[blocked]['errno']==-130 and rs[blocked]['recovery_pending']
  assert rs[6]['bindings']==rs[0]['bindings']and rs[14]['bindings']==rs[8]['bindings']==rs[20]['bindings']
  assert rs[22]['bindings']==rs[0]['bindings']and not rs[24]['bindings']
  assert not(a.raw/'run/compiled'/f'forbidden-{g}.gz').exists()
  for path in sorted((a.raw/'run/compiled'/f'session-{g}').glob('*.transport.csv.gz')):
   rows=list(csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines()));assert len(rows)==1 and rows[0]['prepare_errno']=='0';transport.append(dict(group=g,file=path.name,**rows[0]))
 assert len(transport)==10 and sum(r['mode']=='write-only'for r in transport)==6 and sum(r['mode']=='frozen'for r in transport)==4
 assert all(int(r['map_flags'])&16 for r in transport if r['mode']=='write-only')
 cs=[json.loads(s)for s in gzip.decompress((a.raw/'global/named-commands.jsonl.gz').read_bytes()).decode().splitlines()];check_named(a.raw/'global','compiled',cs)
 for arm in ['native','compiled']:
  count=1 if arm=='native'else 5;total=0
  for window in range(count):
   body=read('global',arm,f'workload-{window}.log');assert body==read('global','native','workload-0.log')
   rows=list(csv.reader(line for line in body.splitlines()if line.count(',')==3));assert len(rows)==19
   for index,(kind,got,expected,passed)in enumerate(rows):assert passed=='1';checks.append(dict(run='global',arm=arm,group='',phase=window,index=index,kind=kind,result=got,expected=expected,passed=passed));total+=1
  arms.append(dict(run='global',arm=arm,windows=count,checks=total,failed=0))
 patches=list(csv.DictReader(read('global','compiled','entry-bytes.csv').splitlines()));assert len(patches)==25 and all(r['matched']=='1'for r in patches)
 for name,rows in [('arms',arms),('commands',commands),('bindings',bindings),('transport',transport),('refusals',refusals),('recoveries',recoveries),('checks',checks),('entry-bytes',patches)]:write(name,rows)
 if not(a.out/'headline.csv').exists():
  sha=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();rows=list(csv.DictReader(subprocess.check_output(['git','show',sha+':experiments/wk-whole-kernel/linked-coverage/functions.csv'],cwd=ROOT,text=True).splitlines()))
  write('headline',[dict(commit=sha,whole_image_union=len(rows),scheduler=sum(r['scheduler']=='True'for r in rows),BusyBox=sum(r['BusyBox']=='True'for r in rows),RT_gain=0,scope='committed WK evidence union, not simultaneous activation')])
 print(json.dumps(dict(task_checks=sum(r['checks']for r in arms if r['run']=='task'),global_checks=sum(r['checks']for r in arms if r['run']=='global'),transport_failures=len(transport),pending_recoveries=len(recoveries),RT_gain=0)))
if __name__=='__main__':main()
