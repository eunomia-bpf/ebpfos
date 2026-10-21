#!/usr/bin/env python3
"""Check non-root component views and extract all matched timing blocks."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('process_report',Path(__file__).resolve().parents[1]/'process-benefit-20261020/report.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)

def report(raw,destination,earlier=('observed','fixed-observed'),units=(8,100)):
 observed='receipt-observed';base.report(raw,destination,observed=observed,units=units)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 # Multiple diagnostic execs make the generic collector omit descendant credit;
 # count the actual non-root SQLite entries from the UID-keyed map below.
 rows=[r for r in rows if r['metric']not in ['observed_worker_entries','observed_compiled_entries']]
 columns=list(rows[0]);credentials={};nonroot_calls=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in [observed,'priced-1','priced-2']:
  root=raw/run
  for arm in ['native','compiled']:
   workers={r['pid']:str(g)for g in range(2)for r in base.table(root,arm,f'applications-{g}.csv')}
   creds=base.table(root,arm,'cli-credentials.csv');assert len(creds)==(12 if run==observed else 322)
   seen=set()
   for row in creds:
    assert row['errors']=='0'and row['pgrp']in workers and row['parent']==row['pgrp']
    assert row['pid']!=row['parent']and int(row['uid'])==2000+int(row['pgrp'])and row['fsgid']=='502'
    obj=base.table(root,arm,'object-'+workers[row['pgrp']]+'.csv')[0]
    assert (row['device'],row['inode'])==(obj['device'],obj['inode'])
    seen.add(row['uid'])
   assert len(seen)==2
   if run==observed and arm=='compiled':credentials={r['pid']:r for r in creds};assert len(credentials)==len(creds)
   add(kind='credentials',run=run,arm=arm,metric='nonroot_CLI_processes',value=len(creds),detail='two distinct UIDs; supplementary group 603; fs group 502; shared root-owned inode mode 0440; read succeeds and writes fail EACCES')
   for g in range(2):
    offers=base.table(root,arm,f'offers-{g}.csv');assert [(r['policy'],r['index'],r['errors'])for r in offers]==[('1','3','0'),('2','4','0')]
    for row in base.table(root,arm,f'applications-{g}.csv'):
     if arm=='compiled':assert int(row['view_slot'])==(int(row['version'])+2 if int(row['version'])else 0)
  replies=[json.loads(line)for line in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  assert all(r.get('errno',0)==0 for r in replies)
  first_retire=next(i for i,r in enumerate(replies)if r['op']=='retire');retired=replies[first_retire]['retired'];assert len(retired)==8
  assert replies[first_retire+1]['op']=='offer_view'and replies[first_retire+2]['op']=='join'and replies[first_retire+2]['wait_status']==0
  status=next(r for r in reversed(replies)if r['op']=='status');assert len(status['programs'])==8
  assert all(not p['resident']and p['lookup_errno']==-2 for p in status['programs'])
  add(kind='lifetime',run=run,arm='compiled',metric='producer_handles_retired_before_work',value=8,detail='all eight program IDs absent after receiver descendants drain')
 root=raw/observed
 attachments=base.table(root,'compiled','session-0/sample-attachments.csv')
 slots={r['slot']:(r['function'],r['version'])for r in attachments if r['rc']=='0'};assert len(slots)==8
 seen=set()
 for row in base.table(root,'compiled','uid-counts.csv'):
  credential=credentials.get(row['tgid'])
  if credential is None or row['uid']!=credential['uid']or row['pid']!=row['tgid']:continue
  function,version=slots[row['slot']];assert version in ['3','4']and int(row['calls'])>0 and row['pid']==row['tgid']
  group=str(0 if credential['pgrp']==base.table(root,'compiled','applications-0.csv')[0]['pid']else 1)
  seen.add((group,function,version));nonroot_calls+=int(row['calls'])
  add(kind='nonroot CLI entry',run=observed,arm='compiled',group=group,metric=function+':version'+version,value=row['calls'],detail='actual UID '+row['uid']+'; child '+row['tgid'])
 assert seen=={(g,n,v)for g in ['0','1']for n in ['__x64_sys_mmap','__x64_sys_munmap']for v in ['3','4']}
 add(kind='summary',metric='nonroot_CLI_compiled_entries',value=nonroot_calls)
 for run in earlier:
  for arm in ['native','compiled']:
   code=gzip.decompress((raw/run/arm/'launch.rc.gz').read_bytes()).decode().strip()
   add(kind='earlier fixture failure',run=run,arm=arm,metric='launch_rc',value=code,detail='observed: missing bundled loader for real CLI; fixed-observed: workload passes but diagnostic map-name discovery fails')
 with destination.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
 print(dict(nonroot_CLI_entries=nonroot_calls))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--csv',type=Path,required=True);a=p.parse_args();report(a.raw,a.csv)
