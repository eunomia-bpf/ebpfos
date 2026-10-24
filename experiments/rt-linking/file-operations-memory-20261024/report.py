#!/usr/bin/env python3
"""Extract live allocation slots; report neither RSS nor hypothetical copies."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def extract(raw,label,shared=False):
 root=raw/label/'runtime/object-link'
 assert gzip.open(root/'controller.rc.gz','rt').read().strip()=='0'
 assert all(gzip.open(root/(n+'.gz'),'rt').read().strip()=='tsc' for n in ['clock-before','clock-after'])
 assert not any(word in gzip.open(root/'kernel.log.gz','rt').read() for word in ['BUG:', 'WARNING:', 'Oops:'])
 events=[json.loads(line) for line in gzip.open(root/'object-session.jsonl.gz','rt')]
 assert len([e for e in events if e['op']=='prepare' and not e['errno']])==2
 assert all(not e['errno'] for e in events)
 assert all(e['children_drained'] for e in events if e['op']=='join')
 rows=[]
 for version in [7,9]:
  group=list(csv.DictReader(gzip.open(root/('memory-'+str(version)+'.csv.gz'),'rt')))
  assert not any(int(row['errors']) for row in group)
  rows += group
 assert len({row['pgrp'] for row in rows})==2
 if shared:
  for phase in ['one','alias']:
   selected=[row for row in rows if row['phase']==phase]
   assert len(selected)==2
   assert all(int(row['live_tables'])==2 and int(row['live_bytes'])==1024 for row in selected)
  for version in ['7','9']:
   one=next(row for row in rows if row['phase']=='one' and row['version']==version)
   alias=next(row for row in rows if row['phase']=='alias' and row['version']==version)
   assert all(one[key]==alias[key] for key in ['table','view','allocations','frees'])
  race=[row for row in rows if row['phase']=='race']
  assert len(race)==2 and all(int(row['index'])==2048 for row in race)
  assert all(int(row['live_tables'])==0 and int(row['live_bytes'])==0 and row['allocations']==row['frees'] for row in race)
 result=[]
 for phase,count in [('full',512),('half',256),('one',2),('none',0)]:
  phase_rows=[row for row in rows if row['phase']==phase]
  bound=[row for row in phase_rows if int(row['table'])]
  tables={row['table']:int(row['table_bytes']) for row in bound}
  views={row['view']:int(row['view_bytes']) for row in bound}
  expected=(2 if count else 0) if shared else count
  assert len(tables)==expected,(label,phase,len(tables),expected)
  assert len(bound)==count
  assert all(int(row['live_tables'])==expected and int(row['live_bytes'])==sum(tables.values()) for row in phase_rows)
  if count:assert len(views)==2 and set(views.values())=={64} and set(tables.values())=={512}
  else:assert all(row['allocations']==row['frees'] for row in phase_rows)
  result.append(dict(run=label,phase=phase,files=count,operation_tables=len(tables),operation_bytes=sum(tables.values()),retained_view_arrays_bytes=128,combined_binding_bytes=sum(tables.values())+128))
 return result,rows


def global_fix(raw):
 root=raw/'global-fix/shared-global-fix'
 assert gzip.open(root/'client.rc.gz','rt').read().strip()=='0'
 assert all(gzip.open(root/(n+'.gz'),'rt').read().strip()=='tsc' for n in ['clock-before','clock-after'])
 assert not any(word in gzip.open(root/'kernel.log.gz','rt').read() for word in ['BUG:', 'WARNING:', 'Oops:'])
 rows=list(csv.DictReader(gzip.open(root/'object-views.csv.gz','rt')))
 assert not any(int(row['errors']) for row in rows)
 running=[row for row in rows if row['phase']=='co-running']
 assert len(running)==32 and len({row['pgrp'] for row in running})==2
 spans=[]
 for version in ['0','1']:
  own=[row for row in running if row['version']==version]
  assert len(own)==16
  assert all(int(row['bytes'])==int(row['iterations'])*(512 if version=='0' else 1024) for row in own)
  spans.append((min(int(row['begin_ns']) for row in own),max(int(row['end_ns']) for row in own)))
 overlap=min(end for begin,end in spans)-max(begin for begin,end in spans)
 assert overlap>0
 assert {int(row['bytes']) for row in rows if row['phase']=='worker'}=={512,1024}
 assert all(row['native_id']=='0' for row in rows if row['phase']=='worker')
 observers=[row for row in rows if row['phase'] in ['unbound-after-fix','after-fix']]
 assert len(observers)==3 and all(row['native_id']=='90' for row in observers)
 final=next(row for row in rows if row['phase']=='final-counts')
 assert final['iterations']=='32130' and final['bytes']=='0'
 return [dict(check='global_fix_private_calls',value=final['iterations'],scope='Separate native fixture; ABI checked; artificial global read fix'),dict(check='global_fix_observers',value=len(observers),scope='Two private read_iter groups plus global coordinator see 0x5a'),dict(check='global_fix_overlap_ns',value=overlap,scope='Measured co-running spans; no dispatch-cost claim')]


def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-file-operations-memory-20261024-01'));p.add_argument('--out',type=Path,default=Path(__file__).parent);a=p.parse_args()
 baseline,_=extract(a.raw,'baseline-1');shared,shared_rows=extract(a.raw,'shared-1',shared=True)
 result=baseline+shared
 with (a.out/'results.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=result[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(result)
 # Keep only the small phase totals; raw per-file addresses stay untracked.
 savings=[]
 for old,new in zip(baseline,shared):
  assert old['phase']==new['phase'] and old['files']==new['files']
  savings.append(dict(phase=old['phase'],files=old['files'],baseline_operation_bytes=old['operation_bytes'],shared_operation_bytes=new['operation_bytes'],saved_allocation_bytes=old['operation_bytes']-new['operation_bytes']))
 with (a.out/'savings.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=savings[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(savings)
 checks=[dict(check='alias_survives_original_close',value=len([row for row in shared_rows if row['phase']=='alias']),scope='Same table and allocation counters after dup and original close'),dict(check='concurrent_reopen_calls',value=sum(int(row['index']) for row in shared_rows if row['phase']=='race'),scope='Two groups; parent and child open seek close; zero mismatches'),dict(check='tables_after_reopen',value=0,scope='Both probes see zero live bytes and balanced allocation/free counts')]+global_fix(a.raw)
 with (a.out/'checks.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=checks[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(checks)
 print('KVM allocation comparison passes:512 files share two tables;261120 slab bytes saved;aliases survive;4096 concurrent reopen calls pass;last close frees all tables')
if __name__=='__main__':main()
