#!/usr/bin/env python3
"""Extract cross-view memory sharing, final owners and full-operation costs."""
import argparse,csv,gzip,io,math,statistics,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,HERE/'process_report.py','--run',a.run,'--out',a.out],check=True)
 def read(arm,name):return gzip.decompress((a.run/arm/(name+'.gz')).read_bytes()).decode()
 def write(name,rows):
  with(a.out/name).open('w',newline='')as stream:
   writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
  assert(a.out/name).stat().st_size<=1000000
 outcomes=[];operations=[];costs=[];lifetime=[]
 for arm in ['native','compiled']:
  assert read(arm,'shared.rc').strip()=='0'
  rows=list(csv.reader(io.StringIO(read(arm,'shared.csv'))))
  summary=[r for r in rows if r[0]=='shared-summary'];assert summary==[['shared-summary',arm,'2','2','256','4','49152','2','0']]
  workers=[r for r in rows if r[0]=='shared-worker'];assert len(workers)==2 and len({r[3]for r in workers})==2
  for group in range(2):
   worker=next(r for r in workers if r[1]==str(group));assert worker[2]==worker[3]and worker[4:]==['128','2','24576','1','0']
   outcomes.append(dict(arm=arm,group=group,selected_process_version=group,own_object_version=group,received_object_version=1-group,fresh_mapping_checks=128,last_child_mapping_checks=2,received_writes_seen_in_creator=1,held_alias_bytes_checked=24576,missing_process_view_refused=1,errors=0))
  measured=[r for r in rows if r[0]=='operation'];assert len(measured)==896
  for r in measured:
   group,version,operation,iteration,ns=int(r[1]),int(r[2]),r[3],int(r[4]),int(r[5]);assert ns>0
   operations.append(dict(arm=arm,group=group,process_version=group,object_version=version,route='own'if group==version else'received',operation=operation,iteration=iteration,elapsed_ns=ns))
  for group in range(2):
   for version in range(2):
    for operation in ['create','map','split','unmap']:
     selected=[r for r in measured if r[1:4]==[str(group),str(version),operation]]
     if operation=='create'and group!=version:assert not selected;continue
     assert len(selected)==64 and {int(r[4])for r in selected}==set(range(64))
     values=sorted(int(r[5])for r in selected)
     costs.append(dict(arm=arm,group=group,process_version=group,object_version=version,route='own'if group==version else'received',operation=operation,samples=64,median_ns=statistics.median(values),p99_ns=values[math.ceil(.99*len(values))-1],max_ns=max(values),clock='CLOCK_MONOTONIC_RAW',scope='one userspace syscall bracket; create excludes close; split excludes restoring write permission'))
  if arm=='compiled':
   loaded=[r for r in rows if r[0]=='shared-loaded'];assert len(loaded)==2
   actual=[r for r in rows if r[0]=='shared-lifetime'];assert len(actual)==6
   for version in range(2):
    source=next(r for r in loaded if r[1]==str(version));assert source[3:]==[str(6 if version==0 else 8),'2']
    for phase in ['mappings','child-mappings','retired']:
     entry=next(r for r in actual if r[1]==str(version)and r[3]==phase);assert entry[2]==source[2]and entry[4]=='1'
     lifetime.append(dict(version=version,program_id=int(source[2]),phase=phase,expected='gone'if phase=='retired'else'alive',passed=1))
 assert read('compiled','ownership.rc').strip()=='0'
 ownership=list(csv.DictReader(io.StringIO(read('compiled','ownership.csv'))));assert len(ownership)==4
 assert [r['case']for r in ownership]==['partial-table','response-copy','sole-mapping','sole-mapping']
 assert [r['result']for r in ownership]==['-22','-14','0','0']and all(r['released_after_last_owner']=='1'for r in ownership)
 for name,data in [('sharing.csv',outcomes),('operations.csv',operations),('operation-costs.csv',costs),('shared-lifetime.csv',lifetime),('ownership.csv',ownership)]:write(name,data)
if __name__=='__main__':main()
