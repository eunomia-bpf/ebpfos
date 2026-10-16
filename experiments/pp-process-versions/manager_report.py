#!/usr/bin/env python3
"""Extract verified view publication and the unchanged per-process workload."""
import argparse,csv,gzip,io,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 subprocess.run([sys.executable,HERE/'shared_report.py','--run',a.run,'--out',a.out],check=True)
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def write(name,rows):
  with(a.out/name).open('w',newline='')as stream:
   writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
  assert(a.out/name).stat().st_size<=1000000
 for arm in ['native','compiled']:
  for step in ['owner','peer','owner-remove','peer-remove']:assert read(a.run/arm,step+'.rc').strip()=='0'
 requests=[]
 for path in sorted((a.run/'compiled').glob('manager-*.csv.gz')):
  if path.name=='manager-controls.csv.gz':continue
  for r in csv.reader(io.StringIO(gzip.decompress(path.read_bytes()).decode())):
   assert len(r)==7 and int(r[2])==21
   requests.append(dict(journal=path.name,request=int(r[0]),manager_program_id=int(r[1]),processed_instructions=int(r[2]),source_count=int(r[3]),source_bytes=int(r[4]),generation=int(r[5]),result=int(r[6]),published=int(r[6])>=0))
 assert len(requests)==18 and sum(r['published']for r in requests)==8
 assert len({r['manager_program_id']for r in requests})==18
 assert any(r['source_count']==2 and r['source_bytes']==24 and r['result']==-22 for r in requests)
 controls=list(csv.DictReader(io.StringIO(read(a.run/'compiled','manager-controls.csv'))));assert len(controls)==6
 assert [r['result']for r in controls]==['-13','-22','-22','-22','-22','-22']and all(r['published']=='0'for r in controls)
 assert read(a.run/'compiled','manager-controls.rc').strip()==read(a.run/'compiled','boundary.rc').strip()=='0'
 boundaries=list(csv.DictReader(io.StringIO(read(a.run/'compiled','boundary.csv'))));assert len(boundaries)==14
 for version in '01':
  selected=[r for r in boundaries if r['version']==version]
  assert [r['case']for r in selected]==['producer-unloaded','consumer-unloaded','owner-held','consumer-reloaded','producer-reloaded','old-table-call','program-retired']
  assert [r['result']for r in selected]==['0','0','-11','0','0','0','0']and len({r['program_id']for r in selected})==1
 builtin=json.loads(read(a.run,'builtin-build.log').splitlines()[0]);assert builtin['rc']==0
 write('requests.csv',requests);write('manager-controls.csv',controls);write('boundaries.csv',boundaries)
 write('publication.csv',[dict(requests=18,manager_loads=18,manager_processed_instructions=21,published_tables=8,refused_requests=10,admission_refusals=2,bytecode_limit=1000000,scope='cold publication only; no manager on policy-call path')])
 write('builtin.csv',[dict(scope=builtin['scope'],result=0,execution_claim=0)])
 prefix=a.run.name.rsplit('-',1)[0];attempts=[]
 for number,result in [(1,'native/compiled publication and workload pass; new negative controls not yet present'),(2,'workload passes; negative test mistakenly submits sleepable program and fails its expectation'),(3,'host build stops at C++ enum argument'),(4,'native/compiled workload and all manager controls pass')]:
  root=a.run.with_name(prefix+'-'+str(number).zfill(2));assert root.exists()
  if number==2:assert read(root/'compiled','manager-controls.rc').strip()=='2'
  if number==3:assert(root/'failure.log.gz').exists()and not(root/'compiled').exists()
  attempts.append(dict(raw=str(root),result=result,all_requested_controls_pass=int(number==4)))
 write('attempts.csv',attempts)
 for path in a.out.glob('*.csv'):path.write_bytes(path.read_bytes().replace(b'\r\n',b'\n'))
if __name__=='__main__':main()
