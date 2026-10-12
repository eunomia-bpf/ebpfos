#!/usr/bin/env python3
"""Extract small publication tables and compare every retained min/max observation."""
import csv,gzip,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUNS=[ROOT/f'results/rt-kfunc-link-20261012-{i:02d}' for i in range(1,8)]
def read(path):return gzip.decompress(path.read_bytes()).decode()
def table(name,rows):
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000
def main():
 links=[];loads=[]
 for run in RUNS:
  for row in json.loads(read(run/'link-controls.json.gz')):links.append(dict(run=run.name,**row))
  if not (run/'native').exists():
   loads.append(dict(run=run.name,case='preparation',rc=1,admitted='',error='',calls=0,diagnostic='controller lacks L1 component flag header'));continue
  for guest,cases in [('native',['native']),('compiled',['matching','scalar','short','missing'])]:
   for case in cases:
    log=read(run/guest/(case+'.log.gz'));rc=int(read(run/guest/(case+'.rc.gz')))
    load=re.search(r'LOAD case=\w+ admitted=(\d+) error=(-?\d+)',log)
    result=re.search(r'RESULT calls=(\d+) failures=(\d+)',log)
    verifier=run/guest/(case+'.verifier.gz');diagnostic=''
    if verifier.exists():
     lines=[line for line in read(verifier).splitlines() if line and not line.startswith(('func#','processed '))]
     if not load or load[1]=='0':diagnostic=next((line for line in lines if not line[0].isdigit()),'')
    if not diagnostic:
     diagnostic=next((line for line in log.splitlines() if 'incompatible' in line or 'not found' in line),'')
    loads.append(dict(run=run.name,case=case,rc=rc,admitted=load[1] if load else '',error=load[2] if load else '',
     calls=int(result[1]) if result else 0,diagnostic=diagnostic[:300]))
 final=RUNS[-1]
 for case in ('matching','scalar','short','missing'):
  assert int(read(final/'compiled'/(case+'.rc.gz')))==0
 native=read(final/'native/native.log.gz');compiled=read(final/'compiled/matching.log.gz')
 def states(log):return [list(map(int,line.split(','))) for line in log.splitlines() if line[:1].isdigit() and ',' in line]
 left,right=states(native),states(compiled)
 assert len(left)==16384 and left==right
 assert 'incompatible with vmlinux' in read(final/'compiled/scalar.log.gz')
 assert 'not found in kernel or module BTFs' in read(final/'compiled/missing.log.gz')
 assert 'LOAD case=short admitted=0' in read(final/'compiled/short.log.gz')
 assert 'cannot pass in iter at an offset=-4' in read(final/'compiled/short.verifier.gz')
 table('kfunc-linking.csv',links)
 table('kfunc-loading.csv',loads)
 rows=[]
 for index in sorted({0,1,8191,8192,8193,16383,*range(0,16384,512)}):
  for side,values in [('native',left),('compiled',right)]:
   rows.append(dict(zip(['side','call','operation','time','measurement','returned','t0','v0','t1','v1','t2','v2','calls'],[side,*values[index]])))
 table('kfunc-states.csv',rows)
 controls=json.loads(read(RUNS[2]/'global-controls.json.gz'))
 table('kfunc-global-controls.csv',controls)
 print('16384 complete observations match; link/load/global extracts written.')
if __name__=='__main__':main()
