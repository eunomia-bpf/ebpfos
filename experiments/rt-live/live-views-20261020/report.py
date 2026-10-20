#!/usr/bin/env python3
"""Check live component delivery and extract the paired process measurements."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('process_report',Path(__file__).resolve().parents[1]/'process-benefit-20261020/report.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)

def report(raw,destination):
 base.report(raw,destination,observed='fixed-observed')
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);descendants=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ['fixed-observed','priced-1','priced-2']:
  root=raw/run
  for arm in ['native','compiled']:
   for group in range(2):
    offers=base.table(root,arm,f'offers-{group}.csv')
    assert [(r['policy'],r['index'],r['errors'])for r in offers]==[('1','3','0'),('2','4','0')]
    for r in base.table(root,arm,f'applications-{group}.csv'):
     if arm=='compiled':assert int(r['view_slot'])==(int(r['version'])+2 if int(r['version'])else 0)
    add(kind='live delivery',run=run,arm=arm,group=group,metric='accepted_views',value=2,detail='already-running group; logical policies 1/2 use newly linked slots 3/4')
  replies=[json.loads(line)for line in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).decode().splitlines()]
  assert all(r.get('errno',0)==0 for r in replies)
  retired=[r for r in replies if r['op']=='retire'][0]['retired'];assert len(retired)==8
  assert replies[2]['op']=='spawn'and replies[2]['ready']
  assert replies[9]['op']=='retire'and replies[10]['op']=='offer_view'and replies[11]['op']=='join'and replies[11]['wait_status']==0
  status=replies[-1];assert status['op']=='status'and len(status['programs'])==8
  assert all(not p['resident']and p['lookup_errno']==-2 for p in status['programs'])
  add(kind='lifetime',run=run,arm='compiled',metric='producer_handles_retired_before_work',value=len(retired),detail='receiver view references keep programs alive; all eight IDs absent after descendants drain')
 root=raw/'fixed-observed'
 workers={r['pid']:r['group']for g in range(2)for r in base.table(root,'compiled',f'applications-{g}.csv')}
 parents={r['pid']:r['parent']for r in base.table(root,'compiled','session-0/process-parents.csv')}
 counts=base.table(root,'compiled','session-0/call-counts-pid.csv');seen=set()
 for row in counts:
  group=workers.get(parents.get(row['tgid'],''))
  if group is None:continue
  assert row['version']in ['3','4']and int(row['calls'])>0
  descendants+=int(row['calls']);seen.add((group,row['function'],row['version']))
  add(kind='CLI descendant',run='fixed-observed',arm='compiled',group=group,metric=row['function']+':version'+row['version'],value=row['calls'],detail='actual child '+row['tgid']+'; parent '+parents[row['tgid']])
 names={r['function']for r in counts}
 assert seen=={(g,n,v)for g in ['0','1']for n in names for v in ['3','4']}
 add(kind='summary',metric='CLI_descendant_entries',value=descendants)
 for run in ['observed','rebuilt']:
  root=raw/run
  replies=[json.loads(line)for line in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).decode().splitlines()]
  differential=[r for r in replies if r['op']in ['spawn','join']]
  add(kind='earlier failure',run=run,metric='differential',value=json.dumps(differential,separators=(',',':')),detail='worker failed before readiness; original cause not isolated; controlled descriptor bug reported separately')
 with destination.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
 print(dict(CLI_descendant_entries=descendants))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--csv',type=Path,required=True);a=p.parse_args();report(a.raw,a.csv)
