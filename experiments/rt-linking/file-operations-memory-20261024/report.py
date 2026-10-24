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


def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-file-operations-memory-20261024-01'));p.add_argument('--out',type=Path,default=Path(__file__).parent);a=p.parse_args()
 result,rows=extract(a.raw,'baseline-1')
 with (a.out/'results.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=result[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(result)
 # Keep only the small phase totals; raw per-file addresses stay untracked.
 print('KVM allocation baseline passes:512 operation tables,262144 slab bytes;last close frees all tables')
if __name__=='__main__':main()
