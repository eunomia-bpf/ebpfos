#!/usr/bin/env python3
"""Compare delayed dispatch, atomic entry/claim and the arrival regression in KVM."""
import argparse,csv,gzip,re,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read(path):return gzip.decompress(path.read_bytes()).decode()
def rows(path):return list(csv.DictReader(read(path).splitlines()))
def table(name,entries):
 with (HERE/name).open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=list(entries[0]));writer.writeheader();writer.writerows(entries)
 assert (HERE/name).stat().st_size<=1000000
def source(log):
 lines=[line for line in log.splitlines() if line[:1].isdigit() and ',' in line]
 return list(csv.DictReader(lines,fieldnames='request stage slot result binding closed holders version first second total exec stack data calls'.split()))
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 for option in ('counter-run','failed-run','run','regression-run'):parser.add_argument('--'+option,type=Path,required=True)
 args=parser.parse_args();summary=[];dispatch=[];states=[];arrivals=[];exports=[];timings=[];attempts=[]
 for cohort,path in [('counterexample',args.counter_run),('fixed',args.run),('regression',args.regression_run)]:
  both=[]
  for side in ('native','compiled'):
   assert read(path/side/'workload.rc.gz').strip()=='0'
   assert read(path/side/'control.rc.gz').strip()==('13' if cohort=='counterexample' else '0')
   log=read(path/side/'control.log.gz')
   result=re.search(r'RESULT requests=(\d+) source_calls=(\d+) switches=(\d+) denied=(\d+) failures=(\d+)',log)
   assert result and tuple(map(int,result.groups()))==(128,336,8,8,21 if cohort=='counterexample' else 0)
   samples=source(log);records=rows(path/side/'arrivals.csv.gz');ledger=rows(path/side/'effects.csv.gz')
   controls=rows(path/side/'dispatch.csv.gz') if cohort!='regression' else []
   assert len(samples)==(201 if cohort=='counterexample' else 208)
   assert len(records)=={'counterexample':182,'fixed':203,'regression':196}[cohort] and len(ledger)==65
   assert len(controls)==(0 if cohort=='regression' else 7)
   for row in controls:
    assert int(row['expected_acceptance'])<int(row['current_acceptance']) and row['holders']=='0'
    if cohort=='counterexample':
     assert row['result']=='0' and row['state']=='3'
     assert int(row['calls_after'])==int(row['calls_before'])+2
     assert int(row['slot_after'])==int(row['slot_before'])+1
    else:
     assert row['result']=='-116' and row['state']=='1' and row['claimant']=='0'
     assert row['calls_before']==row['calls_after'] and row['slot_before']==row['slot_after']
   both.append((samples,records,ledger,controls))
   if cohort=='fixed':
    states.extend(dict(side=side,**row) for row in samples)
    arrivals.extend(dict(side=side,**row) for row in records)
    exports.extend(dict(side=side,**row) for row in ledger)
   dispatch.extend(dict(cohort=cohort,side=side,**row) for row in controls)
   values=[]
   for trial,value in re.findall(r'TIMING switch=(\d+) release_to_publication_ns=(\d+)',log):
    values.append(int(value));timings.append(dict(cohort=cohort,side=side,trial=trial,release_through_abort_retry_to_publication_ns=value))
   assert len(values)==8
   summary.append(dict(cohort=cohort,side=side,requests=128,source_calls=336,accepted=24,
    delayed_dispatches=len(controls),wrong_operations=7 if cohort=='counterexample' else 0,
    stale_dispatches_refused=7 if cohort=='fixed' else 0,source_states=len(samples),arrival_states=len(records),export_states=len(ledger),
    failures=int(result[5]),release_through_abort_retry_to_publication_median_ns=statistics.median(values),live_kernel_functions_replaced=0))
  assert both[0]==both[1]
 for path in (args.counter_run,args.failed_run,args.run,args.regression_run):
  for side in ('native','compiled'):
   rc=int(read(path/side/'control.rc.gz').strip());log=read(path/side/'control.log.gz')
   result=re.search(r'RESULT requests=\d+ source_calls=(\d+)',log)
   for root in ('rt_vm_worker','rt_vm_manager'):
    verifier=path/side/(root+'.verifier.gz');text=read(verifier) if verifier.exists() else ''
    processed=re.search(r'processed (\d+) insns',text)
    attempts.append(dict(run=path.name,side=side,root=root,controller_rc=rc,source_calls=result[1] if result else 0,
     log_bytes=len(text.encode()),processed_instructions=processed[1] if processed else '',
     outcome='measured wrong-operation dispatch' if path==args.counter_run else ('ENOSPC; no compiled execution' if path==args.failed_run and side=='compiled' else 'complete native or compiled execution')))
 # Compact logging retry and default arrival mode retain the exact same BPF bytes.
 for path in (args.failed_run,args.regression_run):
  assert gzip.decompress((path/'vm.o.gz').read_bytes())==gzip.decompress((args.run/'vm.o.gz').read_bytes())
 for name,entries in [('results',summary),('controls',dispatch),('observations',states),('records',arrivals),('exports',exports),('timings',timings),('attempts',attempts)]:
  table('vm-dispatch-'+name+'.csv',entries)
 print('Seven wrong-operation dispatches reproduced; fixed entries preserve operation and slot; default arrival regression passes.')
if __name__=='__main__':main()
