#!/usr/bin/env python3
"""Extract every real-entry trace duration; retain outliers and scope."""
from pathlib import Path
import argparse,csv,gzip,io,re
HERE=Path(__file__).resolve().parent
def rows(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def quantile(values,p):
 a=sorted(values);x=(len(a)-1)*p;i=int(x);return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(x-i)
def write(name,items):
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator='\n');w.writeheader();w.writerows(items)
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--compiled',required=True);p.add_argument('--native',required=True);a=p.parse_args();allrows=[];summaries=[];checks=[];admission=[];inner=[]
 for label in [a.compiled,a.native]:
  directory=a.raw/label
  assert gzip.decompress((directory/'control.rc.gz').read_bytes()).strip()==b'0'
  for r in rows(directory/'checks.csv.gz'):
   assert r['clock_before']==r['clock_after']=='tsc'
   assert r['count_before']==r['count_after']=='0'
   assert r['phase'].startswith('native') or int(r['count_validation'])>0
   checks.append(dict(guest=label,**r))
  admission.extend(dict(guest=label,**r) for r in rows(directory/'admission.csv.gz'))
  for path in sorted(directory.glob('*-graph.txt.gz')):
   phase=path.name.removesuffix('-graph.txt.gz');text=gzip.decompress(path.read_bytes()).decode();phase_rows=[]
   for m in re.finditer(r'busybox-(\d+)\s*\|\s*[+!#*@$ ]*([0-9.]+) us\s*\|\s*randomize_page\(\);',text):
    phase_rows.append(dict(guest=label,phase=phase,index=len(phase_rows),pid=int(m[1]),elapsed_ns=float(m[2])*1000))
   assert len(phase_rows)==80,(phase,len(phase_rows))
   assert len({r['pid'] for r in phase_rows})==80,(phase,'ambiguous task join')
   allrows.extend(phase_rows)
   for scope,sample in [('all80',phase_rows),('first64',phase_rows[:64]),('last16',phase_rows[64:])]:
    values=[r['elapsed_ns'] for r in sample]
    summaries.append(dict(guest=label,phase=phase,scope=scope,count=len(values),median_ns=quantile(values,.5),p90_ns=quantile(values,.9),p99_ns=quantile(values,.99),min_ns=min(values),max_ns=max(values)))
  lookup={(r['phase'],r['pid']):r for r in allrows if r['guest']==label}
  for r in rows(directory/'inner.csv.gz'):
   task=int(r['task']);assert task>>32==task&0xffffffff
   outside=lookup[(r['phase'],task&0xffffffff)];duration=int(r['end'])-int(r['begin']);assert 0<duration<=outside['elapsed_ns']
   inner.append(dict(guest=label,phase=r['phase'],pid=task&0xffffffff,start=r['start'],range=r['range'],value=r['value'],inner_ns=duration,outer_ns=outside['elapsed_ns'],outside_inner_ns=outside['elapsed_ns']-duration))
 assert len(inner)==192
 for name,data in [('latency.csv',allrows),('summary.csv',summaries),('checks.csv',checks),('admission.csv',admission),('inner.csv',inner)]:write(name,data)
 attempts=[]
 for directory in sorted((a.raw/'attempts').iterdir()):
  failure=directory/'failure.log.gz';attempts.append(dict(attempt=directory.name,outcome='failed' if failure.exists() else 'complete',final=directory.name in (a.compiled,a.native)))
 write('attempts.csv',attempts)
 print(f'{len(allrows)} outer source calls; {len(inner)} matched inner intervals; {len(admission)} admitted replacement loads')
 for r in summaries:
  if r['scope']=='first64':print(r)
if __name__=='__main__':main()
