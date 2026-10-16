#!/usr/bin/env python3
"""Report independent producer/consumer use of the common view-file owner."""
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
 integration=[]
 for arm in ['native','compiled']:
  for name in ['owner','peer','module','control','shared','remove','peer-remove','owner-remove']:
   assert read(a.run/arm,name+'.rc').strip()=='0'
  integration.append(dict(arm=arm,owner_modules=1,producer_modules=1,separate_consumer_modules=1,busybox_process_groups=2,load_errors=0,process_errors=0,sharing_errors=0,remove_errors=0))
 assert read(a.run/'compiled','boundary.rc').strip()=='0'
 boundaries=list(csv.DictReader(io.StringIO(read(a.run/'compiled','boundary.csv'))));assert len(boundaries)==14
 cases=['producer-unloaded','consumer-unloaded','owner-held','consumer-reloaded','producer-reloaded','old-table-call','program-retired']
 for version in '01':
  selected=[r for r in boundaries if r['version']==version];assert [r['case']for r in selected]==cases
  assert len({r['program_id']for r in selected})==1
  assert [r['result']for r in selected]==['0','0','-11','0','0','0','0']
 builtin=json.loads(read(a.run,'builtin-build.log').splitlines()[0]);assert builtin['rc']==0
 write('integration.csv',integration);write('boundaries.csv',boundaries)
 write('builtin.csv',[dict(scope=builtin['scope'],result=0,execution_claim=0)])
 # Earlier setup failures remain evidence; only the final pair gets success.
 prefix=a.run.name.rsplit('-',1)[0];attempts=[]
 for number,phase,result in [(1,'host build','missing exported-helper prototype'),(2,'KVM compiled','local header rejects foreign table at first measurement'),(3,'host build','misleading-indentation warning'),(4,'host build','diagnostic remove name conflicts with stdio'),(5,'KVM native and compiled','all controls pass')]:
  root=a.run.with_name(prefix+'-'+str(number).zfill(2));assert root.exists()
  if number==2:assert read(root/'compiled','control.rc').strip()=='16'
  if number in [1,3,4]:assert(root/'failure.log.gz').exists()and not(root/'native').exists()and not(root/'compiled').exists()
  attempts.append(dict(raw=str(root),phase=phase,result=result,successful_policy_execution=int(number==5)))
 write('attempts.csv',attempts)
 # The older report writers use CRLF; normalize only these new extracts.
 for path in a.out.glob('*.csv'):path.write_bytes(path.read_bytes().replace(b'\r\n',b'\n'))
if __name__=='__main__':main()
