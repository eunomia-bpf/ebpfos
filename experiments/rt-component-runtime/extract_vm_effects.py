#!/usr/bin/env python3
"""Extract the separate KVM accounting and export-ledger differential."""
import argparse,csv,gzip,json,re,statistics
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def read(path):
 return gzip.decompress(path.read_bytes()).decode()

def table(name,rows):
 with (HERE/name).open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
  writer.writeheader();writer.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--run',type=Path,required=True)
 parser.add_argument('--failed-run',type=Path,help='Retained manager context-bound rejection')
 args=parser.parse_args();run=args.run
 assert json.loads(read(run/'context.json.gz'))['effects']
 observations=[];effects=[];timings=[];results=[];source_rows=[];effect_rows=[]
 columns='request stage slot result binding closed holders version first second total exec stack data calls'.split()
 for side in ('native','compiled'):
  assert read(run/side/'workload.rc.gz').strip()=='0'
  assert read(run/side/'control.rc.gz').strip()=='0'
  log=read(run/side/'control.log.gz')
  lines=[line for line in log.splitlines() if line[:1].isdigit() and ',' in line]
  source_rows.append(lines)
  for row in csv.DictReader(lines,fieldnames=columns):observations.append(dict(side=side,**row))
  result=re.search(r'RESULT requests=(\d+) source_calls=(\d+) switches=(\d+) denied=(\d+) failures=(\d+)',log)
  assert result and tuple(map(int,result.groups()))==(128,288,8,8,0)
  ledger_result=re.search(r'EFFECTS rollbacks=(\d+) removals=(\d+) reactivations=(\d+) refused_removals=(\d+) failures=(\d+)',log)
  assert ledger_result and tuple(map(int,ledger_result.groups()))==(8,16,8,8,0)
  entries=list(csv.DictReader(read(run/side/'effects.csv.gz').splitlines()))
  effect_rows.append(entries)
  assert len(entries)==65
  for stage in ('partial_publication_reversed','aborted_entry_closed','replacement_published','superseded_removed',
                'invalid_current_removal_refused','current_removed','removed_entry_closed','current_reactivated'):
   assert sum(row['stage']==stage for row in entries)==8
  publications={row['request']:row for row in entries if row['stage']=='replacement_published'}
  for row in entries:
   if row['stage'] in ('initial_publication','replacement_published','current_reactivated','superseded_removed'):
    for slot in (0,1):
     assert row[f'cell{slot}_owner']==row[f'cell{slot}_target']==row['binding']
     assert row[f'cell{slot}_identity']==row['binding_identity'] and int(row['binding_identity'])>0
   if row['stage']=='current_reactivated':
    assert int(row['binding_identity'])>int(publications[row['request']]['binding_identity'])
   if row['stage']=='current_removed':
    assert row['binding']==row['binding_identity']=='0' and row['closed']=='1'
    for slot in (0,1):assert row[f'cell{slot}_owner']==row[f'cell{slot}_target']==row[f'cell{slot}_identity']=='0'
  effects.extend(dict(side=side,**row) for row in entries)
  values=[]
  for trial,value in re.findall(r'TIMING switch=(\d+) release_to_publication_ns=(\d+)',log):
   values.append(int(value));timings.append(dict(side=side,trial=trial,release_through_abort_retry_to_publication_ns=value))
  assert len(values)==8
  trace=read(run/side/'workload.trace.gz')
  traced=sum(' vm_stat_account <-' in line for line in trace.splitlines());assert traced>0
  results.append(dict(side=side,requests=128,source_calls=288,switches=8,initial_publications=1,reactivations=8,
   partial_rollbacks=8,superseded_removals=8,current_removals=8,refused_current_removals=8,
   source_observations=len(lines),ledger_observations=len(entries),failures=0,
   release_through_abort_retry_to_publication_median_ns=statistics.median(values),native_workload_function_events=traced,
   live_kernel_functions_replaced=0))
 assert source_rows[0]==source_rows[1] and len(source_rows[0])==176
 assert effect_rows[0]==effect_rows[1]
 table('vm-effects-observations.csv',observations)
 table('vm-effects-ledger.csv',effects)
 table('vm-effects-timings.csv',timings)
 table('vm-effects-results.csv',results)
 attempts=[]
 for path in ([args.failed_run] if args.failed_run else [])+[run]:
  for side in ('native','compiled'):
   log=read(path/side/'control.log.gz')
   result=re.search(r'RESULT requests=(\d+) source_calls=(\d+) switches=(\d+) denied=(\d+) failures=(\d+)',log)
   verifier=path/side/'rt_vm_manager.verifier.gz'
   processed=re.search(r'processed (\d+) insns',read(verifier)) if verifier.exists() else None
   attempts.append(dict(run=path.name,side=side,controller_rc=read(path/side/'control.rc.gz').strip(),
    source_calls=result[2] if result else 0,manager_processed_instructions=processed[1] if processed else '',
    outcome='slot reload after call loses bound; no compiled source execution' if path==args.failed_run and side=='compiled' else 'complete lifecycle passes'))
 table('vm-effects-attempts.csv',attempts)
 print('176 source states and 65 ledger states match; eight partial rollbacks, removals and reactivations per guest.')

if __name__=='__main__':main()
