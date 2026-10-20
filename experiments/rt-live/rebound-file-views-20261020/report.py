#!/usr/bin/env python3
"""Check separate old/new objects at a replaced pathname under process component versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('transfer_report',Path(__file__).resolve().parents[1]/'transferred-file-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 assert next(v for v in rows if v['metric']=='unprivileged_reader_entries')['value']=='4536'
 columns=list(rows[0]);participants=checks=pairs=mixed_pairs=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for row in list(rows):
  if row['kind']=='best uniform comparison'and row['metric']=='paired_ratio_median':
   gain=dict(row);gain.update(metric='paired_median_completion_gain_percent',value=str(100*(1-float(row['value']))),low=str(100*(1-float(row['high']))),high=str(100*(1-float(row['low']))),detail='one minus paired median time ratio; 32 matched blocks; 95% paired bootstrap interval; ratio of medians retained separately')
   rows.append(gain)
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   replaced=table('rebound-participants.csv');keys={(i,s)for i in range(count)for s in range(2)}
   grouped={(int(v['sequence']),int(v['slot'])):v for v in replaced}
   assert len(replaced)==2*count and set(grouped)==keys
   assert {v['pid']for v in replaced}==set(credentials)
   for sequence in range(count):
    sender,receiver=[grouped[sequence,s]for s in range(2)]
    assert sender['creator']==sender['uid']==receiver['creator']and sender['uid']!=receiver['uid']
    assert tuple(sender[k]for k in ['device','old_inode','new_inode'])==tuple(receiver[k]for k in ['device','old_inode','new_inode'])
    assert sender['old_inode']!=sender['new_inode']and sender['pgrp']!=receiver['pgrp']
    for v in [sender,receiver]:
     assert v['checks']=='41'and v['errors']=='0'
     assert (v['pgrp'],v['uid'])==(credentials[v['pid']]['pgrp'],credentials[v['pid']]['uid'])
   assert table('rebound-audit.csv')==[dict(windows=str(count),participants='2',stages='9',errors='0')]
   participants+=2*count;checks+=82*count;pairs+=count
   add(kind='replaced pathname state',run=run,arm=arm,metric='participants',value=2*count,
       detail='old and new inodes at one pathname: both peers retain shared/read-only/private mappings across rename replacement, unlink and both descriptor closes; writes to each object remain separate')
   add(kind='replaced pathname state',run=run,arm=arm,metric='checks',value=82*count)
   add(kind='replaced pathname state',run=run,arm=arm,metric='old_new_object_pairs',value=count)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((grouped[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count))
    assert mixed==(2 if count==6 else 64);mixed_pairs+=mixed
    add(kind='replaced pathname state',run=run,arm=arm,metric='pairs_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');selected=0
    for v in replaced:
     logical=policies.get((v['pgrp'],int(v['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==v['pid']]
     if not wanted:assert not actual;continue
     assert {int(c['version'])for c in actual}=={wanted};selected+=1
    assert selected==8
    add(kind='retained version calls',run=run,arm=arm,metric='replacement_selected_participants',value=selected,
        detail='eight selected CLI PIDs execute exclusively physical version3/4; protocol adds eight mmap and eight munmap calls each; warm-up/native cells have none')
  assert base.table(raw/run,'native','rebound-audit.csv')==base.table(raw/run,'compiled','rebound-audit.csv')
 for metric,value in [('replacement_participants',participants),('replacement_checks',checks),('old_new_object_pairs',pairs),('pairs_shared_by_different_compiled_versions',mixed_pairs)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-transfer-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='retained_transfer_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-rebound-file-views-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
