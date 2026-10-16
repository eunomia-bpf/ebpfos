#!/usr/bin/env python3
"""Report actual per-process table phases, old-object checks and callback costs."""
import argparse,csv,gzip,io,math,statistics
from pathlib import Path
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def text(arm,name):return gzip.decompress((a.run/arm/(name+'.gz')).read_bytes()).decode()
 def write(name,rows):
  with(a.out/name).open('w',newline='')as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
  assert(a.out/name).stat().st_size<=1000000
 phases=[];outcomes=[];costs=[];versions=[[0,1,1,0,0],[1,1,0,0,1]]
 for arm in ['native','compiled']:
  for label in ['module','control','remove']:assert text(arm,label+'.rc').strip()=='0'
  assert text(arm,'clock-before').strip()==text(arm,'clock-after').strip()=='tsc'
  records=list(csv.reader(io.StringIO(text(arm,'cases.csv'))));workers=[r for r in records if r[0]=='worker'];actual=[r for r in records if r[0]=='phase'];summary=next(r for r in records if r[0]=='process-summary')
  assert len(workers)==20 and len(actual)==10 and len({r[4]for r in workers})==2
  assert summary[2:8]==['2','5','20','20','360','10']and summary[-1]=='0'
  group_ids={g:{r[4]for r in workers if r[1:3]==['0',str(versions[g][0])]}for g in range(2)}
  assert all(len(v)==1 for v in group_ids.values())
  group_ids={g:next(iter(v))for g,v in group_ids.items()}
  for group in range(2):
   for phase,version in enumerate(versions[group]):
    row=next(r for r in actual if r[1:3]==[str(group),str(phase)])
    assert row[3:]==[str(version),str(versions[group][0]),'36','1']
    selected=[r for r in workers if r[1]==str(phase)and r[4]==group_ids[group]]
    assert len(selected)==2 and all(r[2]==str(version)and r[5:]==['18','12288']for r in selected)
    phases.append(dict(arm=arm,group=group,phase=phase,current_version=version,old_mapping_version=versions[group][0],workers=2,fork_children=2,new_mapping_checks=36,old_mapping_checks=1,device_file='one shared inherited file plus fresh opens'))
  outcomes.append(dict(arm=arm,busybox_groups=2,phases=5,workers=20,fork_children=20,new_mapping_checks=360,old_mapping_checks=10,cold_refusals=int(summary[8]),errors=0))
  rows=list(csv.DictReader(io.StringIO(text(arm,'costs.csv'))))
  for v in '01':
   selected=[r for r in rows if r['version']==v];assert len(selected)==1024
   assert all(int(r['calls'])==1024 and int(r['sum'])==(0 if v=='1'else -22528)for r in selected)
   values=sorted(int(r['cycles'])*1e6/int(r['calls'])/int(r['tsc_khz'])for r in selected)
   costs.append(dict(arm=arm,version=v,windows=1024,calls_per_window=1024,median_ns_per_call=statistics.median(values),p99_window_ns_per_call=values[math.ceil(.99*len(values))-1],max_window_ns_per_call=max(values),extra_version_selection_instructions=0,scope='callback plus loop; lookup outside bracket; one resident copy'))
 write('phases.csv',phases);write('outcomes.csv',outcomes);write('costs.csv',costs)
if __name__=='__main__':main()
