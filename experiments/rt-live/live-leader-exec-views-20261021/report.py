#!/usr/bin/env python3
"""Check exec by a worker while its thread-group leader is alive."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('surviving_report',Path(__file__).resolve().parents[1]/'surviving-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,leader_mmap_entries=0):
 previous.report(raw,destination,leader_state='S',leader_mmap_entries=leader_mmap_entries)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);leaders=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   before=base.table(raw/run,arm,'surviving-before.csv');assert len(before)==2*count and all(v['leader_state']=='S'and v['errors']=='0'for v in before)
   leaders+=len(before)
   add(kind='exec while leader lives',run=run,arm=arm,metric='sleeping_leaders_checked_before_exec',value=len(before),detail='leader signals readiness and stays in pause; worker confirms sleeping task and signal-zero success, then exec terminates the live leader and takes its process ID; shared-state phases, versions and UID checks use full preceding report')
 add(kind='summary',metric='live_leader_exec_native_compiled_transitions',value=leaders)
 add(kind='fixture protocol',metric='live_leader_checks_per_transition',value=3,detail='readiness flag, sleeping leader state and pthread_kill signal zero; all occur before exec while leader remains in its wait loop')
 retained=json.loads(gzip.decompress((raw/'retained-surviving-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='surviving_default_report_bytes_equal',value=1,detail='default dead-leader report retains its exact historical CSV; live-leader branch is explicit in this run')
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-live-leader-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
