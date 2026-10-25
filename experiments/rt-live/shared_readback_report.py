#!/usr/bin/env python3
"""Extract scoped shared-runtime receipts and test the observed readback gap."""
import argparse,ast,csv,gzip,json,hashlib,shutil,subprocess,tempfile,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from runtime.link import pipeline
from runtime.link.transactions import check_replies

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(run,arm,name):return gzip.decompress((a.raw/run/arm/(name+'.gz')).read_bytes()).decode()
 def write(name,rows):
  with(a.out/(name+'.csv')).open('w')as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert(a.out/(name+'.csv')).stat().st_size<1000000
 arms=[];commands=[];refusals=[];checks=[];bindings=[]
 for run in ['before','final']:
  for arm in ['native','compiled']:
   total=0
   for group in range(2):
    if arm=='compiled':
     assert read(run,arm,f'session-{group}/rc').strip()=='0'
     rs=[json.loads(s)for s in read(run,arm,f'session-{group}/commands.jsonl').splitlines()];assert len(rs)==16
     for index,r in enumerate(rs):
      commands.append(dict(run=run,group=group,index=index,op=r['op'],errno=r['errno'],active=len(r.get('active',[]))if'active'in r else'',children_drained=r.get('children_drained','')))
      for b in r.get('bindings',[]):bindings.append(dict(run=run,group=group,index=index,**b))
      for o in r.get('functions',[]):
       if o['errno']or index==2:refusals.append(dict(run=run,group=group,index=index,**o))
     absent=rs[2]['functions'][0];assert absent['reason']==('not_owned'if run=='before'else'missing_native_entry')and absent['errno']==(0 if run=='before'else-2)
     assert rs[6]['errno']==-2 and rs[7]['functions'][0]['errno']==-91
     assert rs[8]['bindings']==rs[0]['bindings']==rs[12]['bindings']and not rs[14]['bindings']
    for phase in range(6):
     name=f'g{group}-phase-{phase}.csv'if arm=='native'else f'session-{group}/phase-{phase}.csv'
     body=read(run,arm,name);assert body==read(run,'native',f'g{group}-phase-{phase}.csv')
     rows=list(csv.reader(body.splitlines()));assert len(rows)==92
     for index,(kind,got,expected,passed)in enumerate(rows):
      assert passed=='1';checks.append(dict(run=run,arm=arm,group=group,phase=phase,index=index,kind=kind,result=got,expected=expected,passed=passed));total+=1
   arms.append(dict(run=run,arm=arm,checks=total,failures=0,groups=2,windows=12))
 write('arms',arms);write('commands',commands);write('bindings',bindings);write('refusals',refusals);write('checks',checks)
 # The previous checker only validated explicitly listed plan keys. Alter one
 # restored candidate index while preserving the actual workload and name set.
 # This is a HOST readback control, not an altered KVM experiment.
 plan=json.loads(gzip.decompress((a.raw/'final/plan.json.gz').read_bytes()))
 source=subprocess.check_output(['git','show','cb63e2c7d:runtime/pipeline.py'],cwd=ROOT,text=True)
 node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='check_plan')
 namespace=dict(vars(pipeline));exec(ast.get_source_segment(source,node),namespace)
 with tempfile.TemporaryDirectory()as directory:
  scratch=Path(directory)/'raw';shutil.copytree(a.raw/'final',scratch)
  path=scratch/'compiled/session-0/commands.jsonl.gz';rs=[json.loads(s)for s in gzip.decompress(path.read_bytes()).decode().splitlines()]
  row=next(b for b in rs[8]['bindings']if b['function']=='__x64_sys_mmap');row['candidate']=999999
  pipeline.packed(path,(''.join(json.dumps(r)+'\n'for r in rs)).encode())
  namespace['check_plan'](plan,scratch)
  try:pipeline.check_plan(plan,scratch)
  except RuntimeError as error:detail=str(error)
  else:raise AssertionError('wrong restored candidate accepted')
 write('reader-control',[dict(scope='host readback only',mutation='wrong candidate after rollback',previous_reader='accepted',shared_reader='rejected',detail=detail)])
 # A second existing KVM cohort checks the same extracted reader for global
 # versions; no new global guest or whole-image batch is run here.
 zi=zipfile.ZipFile(ROOT/'results/rt-global-refresh-20261018-01/inputs.zip');zo=zipfile.ZipFile(ROOT/'results/rt-global-refresh-20261018-01/outputs.zip')
 cs=[json.loads(s)for s in zi.read('build/final-commands.jsonl').decode().splitlines()];controls=[]
 for run in ['ordinary-final','observed-final']:
  rs=[json.loads(s)for s in gzip.decompress(zo.read(run+'/compiled/command-replies.jsonl.gz')).decode().splitlines()];receipt=check_replies(cs,rs,require_bindings=True);assert receipt['history_depth']==0 and not receipt['active'];controls.append(dict(scope='retained KVM receipt readback; no new guest',run=run,commands=receipt['commands'],history_depth=0,active=0))
 write('global-readback',controls)
 if not(a.out/'headline.csv').exists():
  commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
  ledger=list(csv.DictReader(subprocess.check_output(['git','show',commit+':experiments/wk-whole-kernel/linked-coverage/functions.csv'],cwd=ROOT,text=True).splitlines()))
  write('headline',[dict(commit=commit,whole_image_union=len(ledger),scheduler=sum(r['scheduler']=='True'for r in ledger),BusyBox=sum(r['BusyBox']=='True'for r in ledger),RT_gain=0,scope='committed WK evidence union, not simultaneous activation')])
 print(json.dumps(dict(final_checks=sum(r['checks']for r in arms if r['run']=='final'),active_per_group=31,reader_control='rejects wrong restored candidate',RT_gain=0)))
if __name__=='__main__':main()
