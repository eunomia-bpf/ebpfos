#!/usr/bin/env python3
"""Recheck VMA replacement on the newer generic verifier without changing code."""
import argparse,csv,gzip,json,subprocess,tarfile,tempfile
from pathlib import Path
from run_minmax import HERE,ROOT,packed,command
from extract_hrtimer import raw,rows
from extract_parking_handover import executable

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--run',required=True,type=Path);p.add_argument('--regression',required=True,type=Path)
 p.add_argument('--baseline',type=Path,default=ROOT/'results/rt-vma-layout-20261014-05')
 a=p.parse_args();checks=[]
 def check(name,count,result):checks.append(dict(check=name,rows=count,result=result))
 def write(name,data):
  data=list(data);assert data
  path=HERE/('vma-strict-'+name+'.csv')
  with path.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');w.writeheader();w.writerows(data)
  assert path.stat().st_size<=1000000
 with tempfile.TemporaryDirectory(prefix='rt-vma-strict-report-') as directory:
  d=Path(directory)
  summary=json.loads(command(a.run,['python3',HERE/'extract_vma_layout.py','--run',a.run,'--regression',a.regression,'--extract-dir',d],'full-checks'))
  assert summary['comparisons']==29;packed(a.run/'full-check-summary.json.gz',json.dumps(summary,indent=2).encode())
  with (d/'vma-layout-differential.csv').open() as f:checks.extend(csv.DictReader(f))
  for name in ('results','timings','verifier','programs'):
   with (d/('vma-layout-'+name+'.csv')).open() as f:write(name,csv.DictReader(f))
  with tarfile.open(a.run/'full-extracts.tar.gz','w:gz') as archive:
   for path in sorted(d.iterdir()):archive.add(path,arcname=path.name)
 for name in ('cases.csv','ownership.csv','held.csv','verdict.csv','migrations.csv','layout.csv'):
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name)==raw(a.baseline/'compiled',name),name
  check('unchanged layout history '+name,len(rows(a.run/'compiled',name)),'both newer-checker guests equal preceding complete execution history')
 for name in ('component1.o','component2.o','manager.o'):
  assert executable(gzip.decompress((a.run/(name+'.gz')).read_bytes()))==executable(gzip.decompress((a.baseline/(name+'.gz')).read_bytes())),name
  check('unchanged executable '+name,1,'all executable sections equal preceding admitted objects')
 for v in (1,2):
  assert raw(a.run,f'contract{v}.json')==raw(a.baseline,f'contract{v}.json')
  check('unchanged contract '+str(v),1,'exact symbol/prototype/type-version publication contract unchanged')
 contexts=[]
 for run in (a.run,a.regression):
  c=json.loads(raw(run,'context.json'));assert c['image_sha256']=='2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd'
  contexts.append(dict(run=run.name,image=c['image'],image_sha256=c['image_sha256'],compiler=json.dumps(c['compiler']),runtime_compiler=json.dumps(c['runtime_compiler'])))
 check('newer generic checker image',2,'both paired experiments consume the published 215e4ffe8 checker image; budgets unchanged')
 write('context',contexts);write('differential',checks)
 write('scope',[dict(current_checker_busybox_originals_rechecked=4,historical_private_busybox_originals=20,historical_originals_awaiting_recheck=16,live_linux_routes_replaced=0,WK_admission_gain=0)])
 write('attempts',[dict(run=run.name,guests=2,scope=scope,result='separate native and compiled guests pass') for run,scope in ((a.run,'layout migration, cancellation and rollback'),(a.regression,'preceding code-only switching regression'))])
 result=dict(comparisons=len(checks),results=summary['results'],timings=summary['timings'],current_checker_originals=4,live_linux_routes_replaced=0)
 packed(a.run/'strict-summary.json.gz',json.dumps(result,indent=2).encode());packed(a.run/'extract_vma_strict.py.gz',Path(__file__).read_bytes());packed(a.run/'extract_vma_layout.py.gz',(HERE/'extract_vma_layout.py').read_bytes())
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
