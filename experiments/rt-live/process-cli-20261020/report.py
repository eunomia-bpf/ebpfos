#!/usr/bin/env python3
"""Extend the common process comparison with CLI ancestry and view lifetimes."""
import argparse,csv,importlib.util,sys,gzip
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]/'process-benefit-20261020/report.py'
spec=importlib.util.spec_from_file_location('rt_process_comparison',BASE);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)

def report(raw,destination):
 base.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);descendant_calls=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 root=raw/'observed';workers={r['pid']:r['group']for g in range(2)for r in base.table(root,'compiled',f'applications-{g}.csv')}
 parents={r['pid']:r['parent']for r in base.table(root,'compiled','session-0/process-parents.csv')}
 counts=base.table(root,'compiled','session-0/call-counts-pid.csv');observed=set()
 for row in counts:
  group=workers.get(parents.get(row['tgid'],''))
  if group is None:continue
  assert row['version']in ['1','2']and int(row['calls'])>0
  descendant_calls+=int(row['calls']);observed.add((group,row['function'],row['version']))
  add(kind='CLI descendant',run='observed',arm='compiled',group=group,metric=row['function']+':version'+row['version'],value=row['calls'],detail='child TGID '+row['tgid']+'; direct observed parent '+parents[row['tgid']])
 names={r['function']for r in counts};assert observed=={(g,n,v)for g in ['0','1']for n in names for v in ['1','2']}
 lifetime_checks=0
 for arm in ['native','compiled']:
  for group in range(2):
   controls=base.table(root,arm,f'retirement-{group}.csv');assert len(controls)==16 and len({r['check']for r in controls})==16
   for row in controls:
    wanted=-9 if arm=='compiled'and row['check']in ['retired-index-refuses','retired-incoming-refuses']else 0
    assert int(row['rc'])==int(row['expected'])==wanted and row['errors']=='0';lifetime_checks+=1
    add(kind='view lifetime',run='observed',arm=arm,group=group,metric=row['check'],value=row['rc'],detail='child '+row['child_pid']+'; version '+row['version'])
   if arm=='compiled':
    by_name={r['check']:r for r in controls}
    for label,version in [('old','1'),('new','2')]:
     pid=by_name[label+'-child-after-owner-close']['child_pid'];assert by_name[label+'-child-drained']['child_pid']==pid
     hits=[r for r in counts if r['tgid']==pid];assert {r['function']for r in hits}==names and all(r['version']==version and int(r['calls'])>0 for r in hits)
 add(kind='summary',metric='CLI_descendant_entries',value=descendant_calls)
 add(kind='summary',metric='lifetime_checks',value=lifetime_checks)
 with destination.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
 print(dict(CLI_descendant_calls=descendant_calls,lifetime_checks=lifetime_checks))

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--csv',type=Path,required=True);args=parser.parse_args();report(args.raw,args.csv)
