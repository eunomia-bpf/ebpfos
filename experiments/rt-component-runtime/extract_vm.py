#!/usr/bin/env python3
"""Extract actual BusyBox accounting publication evidence; compare every state."""
import argparse,csv,gzip,json,re,statistics,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def read(path):return gzip.decompress(path.read_bytes()).decode()
def table(name,rows):
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=ROOT/'results/rt-busybox-vm-20261012-06');a=p.parse_args();run=a.run
 observations=[];timings=[];summary=[];both=[]
 for side in ('native','compiled'):
  assert read(run/side/'control.rc.gz').strip()=='0' and read(run/side/'workload.rc.gz').strip()=='0'
  log=read(run/side/'control.log.gz');lines=[l for l in log.splitlines() if l[:1].isdigit() and ',' in l];both.append(lines)
  columns=['request','stage','slot','result','binding','closed','holders','version','first','second','total','exec','stack','data','calls']
  for row in csv.DictReader(lines,fieldnames=columns):observations.append(dict(side=side,**row))
  values=[]
  for trial,value in re.findall(r'TIMING switch=(\d+) release_to_publication_ns=(\d+)',log):
   values.append(int(value));timings.append(dict(side=side,trial=int(trial),release_to_publication_ns=int(value)))
  assert len(values)==8
  result=re.search(r'RESULT requests=(\d+) source_calls=(\d+) switches=(\d+) denied=(\d+) failures=(\d+)',log)
  assert result and tuple(map(int,result.groups()))==(128,288,8,8,0)
  trace=read(run/side/'workload.trace.gz');count=sum(' vm_stat_account <-' in line for line in trace.splitlines());assert count>0
  summary.append(dict(side=side,requests=128,source_calls=288,switches=8,denied=8,observations=len(lines),failures=0,
   release_to_publication_median_ns=statistics.median(values),native_workload_function_events=count,
   live_kernel_functions_replaced=0))
 assert both[0]==both[1] and len(both[0])==176
 table('vm-observations.csv',observations);table('vm-timings.csv',timings);table('vm-results.csv',summary)
 controls=json.loads(read(ROOT/'results/rt-busybox-vm-20261012-03/import-controls.json.gz'));table('vm-import-controls.csv',controls)
 attempts=[]
 for i,cause in enumerate(('selected original IR; header diagnostic only','physical declaration mismatch; missing Dwarf include; qualified/char source mismatch',
   'source matches; encoded imported BTF name does not match ELF symbol','native succeeds; compiled callback loses slot bound',
   'all source calls complete; readiness copy used as a stable state snapshot','complete separate KVM differential passes'),1):
  path=ROOT/f'results/rt-busybox-vm-20261012-{i:02d}'
  for side in ('native','compiled'):
   rc=path/side/'control.rc.gz';log=path/side/'control.log.gz';calls=0
   if log.exists():
    match=re.search(r'RESULT requests=\d+ source_calls=(\d+)',read(log));calls=int(match[1]) if match else 0
   attempts.append(dict(run=path.name,side=side,controller_rc=int(read(rc)) if rc.exists() else '',source_calls=calls,cause=cause))
 table('vm-attempts.csv',attempts)
 names={row['function']:row for row in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')}
 with tarfile.open(ROOT/'results/wk-history/wk-20261012T115821Z.tar.gz','r:gz') as t:
  rows=[json.loads(line) for line in gzip.decompress(t.extractfile('per-function.jsonl.gz').read()).splitlines()]
 selected=next(row for row in rows if row['function']=='vm_stat_account');assert selected['compiled'] and selected['admitted'] and selected['closure_complete']
 trace=names['vm_stat_account'];table('vm-selection.csv',[dict(function='vm_stat_account',source=trace['source'],historical_events=trace['events'],
  historical_busybox_functions=len(names),wk_run='wk-20261012T115821Z',compiled=True,own_admitted=True,closure_complete=True,
  rt_source_functions_tested=1,live_kernel_functions_replaced=0)])
 print('176 complete observations match; BusyBox traces, eight publications and compiler controls extracted.')
if __name__=='__main__':main()
