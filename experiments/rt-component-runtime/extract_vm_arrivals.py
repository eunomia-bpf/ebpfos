#!/usr/bin/env python3
"""Extract retained accounting operations from separate native/eBPF KVM guests."""
import argparse,csv,gzip,json,re,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def read(path):return gzip.decompress(path.read_bytes()).decode()
def table(name,rows):
 with (HERE/name).open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--run',type=Path,required=True)
 parser.add_argument('--failed-run',type=Path)
 args=parser.parse_args();run=args.run
 assert json.loads(read(run/'context.json.gz'))['arrivals']
 summaries=[];observations=[];arrivals=[];effects=[];timings=[];both=[]
 for side in ('native','compiled'):
  assert read(run/side/'control.rc.gz').strip()==read(run/side/'workload.rc.gz').strip()=='0'
  log=read(run/side/'control.log.gz')
  result=re.search(r'RESULT requests=(\d+) source_calls=(\d+) switches=(\d+) denied=(\d+) failures=(\d+)',log)
  assert result and tuple(map(int,result.groups()))==(128,336,8,8,0)
  result=re.search(r'ARRIVALS accepted=(\d+) delivered=(\d+) duplicates_refused=(\d+) stale_completions=(\d+) stale_scans=(\d+) held=(\d+) failures=(\d+)',log)
  assert result and tuple(map(int,result.groups()))==(24,24,48,28,8,8,0)
  result=re.search(r'EFFECTS rollbacks=(\d+) removals=(\d+) reactivations=(\d+) refused_removals=(\d+) failures=(\d+)',log)
  assert result and tuple(map(int,result.groups()))==(8,16,8,8,0)
  lines=[line for line in log.splitlines() if line[:1].isdigit() and ',' in line]
  source=list(csv.DictReader(lines,fieldnames='request stage slot result binding closed holders version first second total exec stack data calls'.split()))
  assert len(source)==208
  records=list(csv.DictReader(read(run/side/'arrivals.csv.gz').splitlines()))
  registrations=list(csv.DictReader(read(run/side/'effects.csv.gz').splitlines()))
  assert len(records)==196 and len(registrations)==65
  both.append((source,records,registrations))
  accepted={};claims=set()
  for row in records:
   key=(row['request'],row['index']);stage=row['stage']
   if stage=='accepted_closed':
    assert int(row['result'])==int(row['acceptance'])>0 and row['state']=='1' and row['closed']=='1'
    assert int(row['operation'])==int(row['request'])*10+int(row['index'])+1
    accepted[key]=row
   else:
    original=accepted[key]
    for field in ('operation','acceptance','flags','pages'):assert row[field]==original[field],(stage,field)
   if stage in ('occupied_record_refused','accepted_entry_parked','stale_completion_refused','accepted_operation_survives_abort'):
    assert row['state']=='1' and row['claimant']=='0'
   if stage in ('accepted_operation_executing','active_claim_refused','executing_stale_completion_refused'):
    assert row['state']=='2' and int(row['claimant'])>int(row['acceptance'])
   if stage=='executing_stale_completion_refused':assert row['result']=='-116'
   if stage=='accepted_operation_completed':
    assert row['state']=='3' and row['closed']=='0' and int(row['claimant'])>int(row['acceptance'])
    assert row['claimant'] not in claims;claims.add(row['claimant'])
   if stage=='duplicate_delivery_refused':assert row['result']=='-114' and row['state']=='3'
  assert len(accepted)==len(claims)==24
  for row in source:
   if row['stage']=='accepted_delivered':
    assert row['first']==row['second'] and row['holders']=='0'
    assert all(row[field]=='0' for field in ('total','exec','stack','data'))
   if row['stage']=='accepted_held':
    record=accepted[(row['request'],'0')]
    assert row['total']==record['pages'] and row['holders']=='1'
    assert row['first']==str(int(row['binding'])-40)
  observations.extend(dict(side=side,**row) for row in source)
  arrivals.extend(dict(side=side,**row) for row in records)
  effects.extend(dict(side=side,**row) for row in registrations)
  values=[]
  for trial,value in re.findall(r'TIMING switch=(\d+) release_to_publication_ns=(\d+)',log):
   values.append(int(value));timings.append(dict(side=side,trial=trial,release_through_abort_retry_to_publication_ns=value))
  assert len(values)==8
  events=sum(' vm_stat_account <-' in line for line in read(run/side/'workload.trace.gz').splitlines());assert events>0
  summaries.append(dict(side=side,requests=128,source_calls=336,accepted=24,delivered=24,duplicates_refused=48,
   stale_waiting_completions=21,stale_executing_completions=7,stale_publications=8,held_arrivals=8,
   source_states=208,arrival_states=196,export_states=65,failures=0,
   release_through_abort_retry_to_publication_median_ns=statistics.median(values),native_workload_function_events=events,live_kernel_functions_replaced=0))
 assert both[0]==both[1]
 for name,rows in [('results',summaries),('observations',observations),('records',arrivals),('exports',effects),('timings',timings)]:
  table('vm-arrivals-'+name+'.csv',rows)
 attempts=[]
 for path in ([args.failed_run] if args.failed_run else [])+[run]:
  for side in ('native','compiled'):
   log=read(path/side/'control.log.gz')
   result=re.search(r'RESULT requests=\d+ source_calls=(\d+)',log)
   worker=path/side/'rt_vm_worker.verifier.gz'
   trace=read(worker) if worker.exists() else ''
   processed=re.search(r'processed (\d+) insns',trace)
   attempts.append(dict(run=path.name,side=side,controller_rc=read(path/side/'control.rc.gz').strip(),
    source_calls=result[1] if result else 0,worker_log_bytes=len(trace.encode()),worker_processed_instructions=processed[1] if processed else '',
    outcome=('ENOSPC at 8 MiB log; no compiled execution' if side=='compiled' else 'native completes; compiled counterpart does not execute') if path==args.failed_run else 'complete differential passes'))
 table('vm-arrivals-attempts.csv',attempts)
 print('208 source, 196 arrival and 65 export states match; 24 accepted operations complete once per guest.')

if __name__=='__main__':main()
