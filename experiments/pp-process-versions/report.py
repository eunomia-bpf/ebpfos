#!/usr/bin/env python3
"""Extract bounded private-view outcomes and 1024-call timing windows."""
import argparse,csv,gzip,io,json,math,statistics
from pathlib import Path
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def text(arm,name):return gzip.decompress((a.run/arm/(name+'.gz')).read_bytes()).decode()
 def write(name,rows):
  with(a.out/name).open('w',newline='')as stream:
   w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
  assert(a.out/name).stat().st_size<=1000000
 outcomes=[];costs=[];workload=[]
 for arm in ['native','compiled']:
  assert all(text(arm,step+'.rc').strip()=='0'for step in ['module','control','remove'])
  assert text(arm,'clock-before').strip()==text(arm,'clock-after').strip()=='tsc'
  records=list(csv.reader(io.StringIO(text(arm,'cases.csv'))));workers=[r for r in records if r[0]=='worker'];summary=next(r for r in records if r[0]=='summary')
  assert len(workers)==4 and len({r[3]for r in workers})==2 and summary[2:5]==['2','4','136']and summary[-1]=='0'
  for version in '01':
   selected=[r for r in workers if r[1]==version];assert len(selected)==2 and len({r[3]for r in selected})==1 and all(r[4:]==['32','34','12288']for r in selected)
   workload.append(dict(arm=arm,version=version,busybox_groups=1,workers=2,fork_children=2,policy_checks=68,checked_bytes_per_mapping=12288))
  outcomes.append(dict(arm=arm,busybox_groups=2,workers=4,fork_children=4,policy_checks=136,cold_refusals=int(summary[5]),old_and_new_mapping_checks=2,module_rc=0,controller_rc=0,remove_rc=0,errors=0))
  rows=list(csv.DictReader(io.StringIO(text(arm,'costs.csv'))))
  for version in '01':
   selected=[r for r in rows if r['version']==version];assert len(selected)==1024
   assert all(int(r['calls'])==1024 and int(r['sum'])==(-22528 if version=='0'else 0)for r in selected)
   values=sorted(int(r['cycles'])/int(r['calls'])for r in selected);khz={int(r['tsc_khz'])for r in selected};assert len(khz)==1 and min(khz)>0
   scale=1e6/next(iter(khz));costs.append(dict(arm=arm,version=version,windows=1024,calls_per_window=1024,total_calls=1048576,tsc_khz=next(iter(khz)),median_cycles_per_call=statistics.median(values),median_ns_per_call=statistics.median(values)*scale,p99_window_ns_per_call=values[math.ceil(.99*len(values))-1]*scale,max_window_ns_per_call=max(values)*scale,scope='existing indirect callback + loop; one resident copy; batch tail'))
 write('outcomes.csv',outcomes);write('workload.csv',workload);write('costs.csv',costs)
 write('binding-cost.csv',[dict(version=v,compiled_median_ns=next(r['median_ns_per_call']for r in costs if r['arm']=='compiled'and r['version']==v),native_median_ns=next(r['median_ns_per_call']for r in costs if r['arm']=='native'and r['version']==v),additional_version_lookup_instructions=0,scope='same existing ops-table call; separate guests; not a speedup proof')for v in '01'])
if __name__=='__main__':main()
