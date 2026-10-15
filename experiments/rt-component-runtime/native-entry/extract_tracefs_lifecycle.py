#!/usr/bin/env python3
"""Report actual eventfs lifetime across compatible component switches."""
import argparse,csv,gzip,json,statistics,subprocess,sys,tempfile
from pathlib import Path
from extract import raw,rows
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--authority-baseline',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 checks=[];tables={}
 def check(name,result):
  assert result,name
  checks.append(dict(check=name,passed=1))
 for run,label in [(a.run,'current'),(a.regression,'fresh_preceding')]:
  with tempfile.TemporaryDirectory(prefix='rt-eventfs-') as d:
   subprocess.run([sys.executable,str(HERE/'extract_tracefs.py'),'--run',str(run),'--out',d,*(['--authority-baseline',str(a.run if run==a.regression else a.authority_baseline)] if a.authority_baseline else [])],check=True)
   scopes=[]
   for f in Path(d).glob('*checks.csv'):
    if 'regression-' in f.name:continue
    data=list(csv.DictReader(f.open()));check(label+' '+f.name,all(r['passed']=='1' for r in data));scopes.append(dict(run=str(run),scope=f.name,checks=len(data),passed=1))
   tables.setdefault('preceding-checks',[]).extend(scopes)
   if label=='current':
    for name in ['tracefs-counts','tracefs-trials','tracefs-gates','tracefs-programs','tracefs-kinds','callback-prefixes','verifier','timings']:
     tables[name]=list(csv.DictReader((Path(d)/(name+'.csv')).open()))
 for mode in ['native','compiled']:
  data=rows(a.run/mode,'tracefs-lifecycle');check(mode+' eight actual event lifetimes',len(data)==8)
  for i,r in enumerate(data):
   check(mode+' retained, deleted and recreated objects '+str(i),r==dict(trial=str(i),retained_directory='1',retained_file='1',deleted_child_errno='2',deleted_path_errno='2',recreated_directory='1',old_directory_errno='2',new_enable='1',removed_again_errno='2'))
  tables.setdefault('eventfs-lifecycle',[]).extend(dict(r,implementation=mode) for r in data)
  for field in ['remove_ns','recreate_ns']:
   values=[int(r[field]) for r in rows(a.run/mode,'tracefs-lifecycle-times')];check(mode+' positive '+field,len(values)==8 and min(values)>0)
   tables.setdefault('eventfs-timings',[]).append(dict(operation=field,implementation=mode,samples=len(values),minimum_ns=min(values),median_ns=statistics.median(values),maximum_ns=max(values)))
 check('native Linux lifecycle results match exactly',rows(a.run/'native','tracefs-lifecycle')==rows(a.run/'compiled','tracefs-lifecycle'))
 final=[r for r in rows(a.run/'compiled','tracefs-counts') if r['trial']=='8']
 check('both compiled versions execute source freed-bit rejection',len(final)==2 and all(int(r['zero'])>0 for r in final))
 tables['native-observer-counts']=[dict(r,version=0) for r in rows(a.run/'native','tracefs-counts') if r['version']=='1']
 # The base report compares each actual native prefix with the sum of versions.
 for mode in ['native','compiled']:
  data=rows(a.run/mode,'tracefs-counts');
  for i in range(8):
   now=[r for r in data if r['trial']==str(i) and (mode=='compiled' or r['version']=='1')]
   before=[r for r in data if r['trial']==str(i-1) and (mode=='compiled' or r['version']=='1')]
   delta=sum(int(r['zero']) for r in now)-sum(int(r['zero']) for r in before)
   check(mode+' actual false callback in lifetime '+str(i),delta>0)
   tables.setdefault('false-results',[]).append(dict(implementation=mode,trial=i,zero_returns=delta))
 tables['source-regression']=[]
 for name in ['source.bc','secondary-source.bc','allocator-source.bc','wait-source.bc','fault-source.bc','sigabi-source.bc','tracefs-source.bc',*['fields'+str(i)+'.tsv' for i in range(1,15)]]:
  equal=gzip.decompress((a.run/(name+'.gz')).read_bytes())==gzip.decompress((a.regression/(name+'.gz')).read_bytes());check(name+' unchanged from fresh baseline',equal);tables['source-regression'].append(dict(input=name,byte_equal=int(equal),previous=str(a.regression)))
 context=json.loads(raw(a.run,'context.json'))
 tables['execution']=[dict(implementation=m,image=context['image'],image_sha256=context['sha256'],vcpus=4,memory_mib=1024,kernel=raw(a.run/m,'version').strip(),limit=1000000,verifier='retained L1 afcb9745d extensions; not latest WK checker') for m in ['native','compiled']]
 tables['checks']=checks
 for name,data in tables.items():
  with (a.out/(name+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (a.out/(name+'.csv')).stat().st_size<=1000000
 (a.run/'extract_tracefs_lifecycle.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 print(json.dumps(dict(lifetime_checks=len(checks),failures=0)))
if __name__=='__main__':main()
