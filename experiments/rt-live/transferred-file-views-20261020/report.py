#!/usr/bin/env python3
"""Check new-file sharing between groups retaining different versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('orphan_report',Path(__file__).resolve().parents[1]/'orphan-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 for row in rows:
  if row['metric']=='total_kvm_boots':row['value']='8'
  if row['metric']=='earlier_failed_pair_kvm_boots':row['value']='2'
 entries=next(v for v in rows if v['metric']=='unprivileged_reader_entries');assert entries['value']=='4408'
 columns=list(rows[0]);participants=checks=files=mixed_files=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   transfers=table('transfer-participants.csv');keys={(i,s)for i in range(count)for s in range(2)}
   grouped={(int(v['sequence']),int(v['slot'])):v for v in transfers}
   assert len(transfers)==2*count and set(grouped)==keys
   assert {v['pid']for v in transfers}==set(credentials)
   for sequence in range(count):
    sender,receiver=[grouped[sequence,s]for s in range(2)]
    assert sender['creator']==sender['uid']==receiver['creator']and sender['uid']!=receiver['uid']
    assert (sender['device'],sender['inode'])==(receiver['device'],receiver['inode'])
    assert sender['pgrp']!=receiver['pgrp']
    for v in [sender,receiver]:
     assert v['checks']=='24'and v['errors']=='0'
     assert (v['pgrp'],v['uid'])==(credentials[v['pid']]['pgrp'],credentials[v['pid']]['uid'])
   assert table('transfer-audit.csv')==[dict(windows=str(count),participants='2',stages='8',errors='0')]
   participants+=2*count;checks+=48*count;files+=count
   add(kind='transferred shared state',run=run,arm=arm,metric='participants',value=2*count,
       detail='new file created by one unprivileged group after view selection; a group-writable directory publishes the file to a distinct-UID peer, then mode0000 and unlink remove future name authority; both descriptors close before shared/read-only/private mappings are checked')
   add(kind='transferred shared state',run=run,arm=arm,metric='checks',value=48*count)
   add(kind='transferred shared state',run=run,arm=arm,metric='new_files',value=count)
   if arm=='compiled':
    policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')}
    mixed=sum({policies.get((grouped[sequence,slot]['pgrp'],sequence),0)for slot in [0,1]}=={1,2}for sequence in range(count))
    assert mixed==(2 if count==6 else 64);mixed_files+=mixed
    add(kind='transferred shared state',run=run,arm=arm,metric='files_shared_by_different_compiled_versions',value=mixed)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');selected=0
    for v in transfers:
     logical=policies.get((v['pgrp'],int(v['sequence'])),0);wanted={0:0,1:3,2:4}[logical]
     actual=[c for c in counts if c['pid']==v['pid']]
     if not wanted:assert not actual;continue
     assert {int(c['version'])for c in actual}=={wanted}
     assert all(sum(int(c['calls'])for c in actual if c['function']==f)>5 for f in ['__x64_sys_mmap','__x64_sys_munmap'])
     selected+=1
    assert selected==8
    add(kind='retained version calls',run=run,arm=arm,metric='transfer_selected_participants',value=selected,
        detail='all eight sampled selected CLI PIDs execute exclusively physical version3/4; warm-up/native cells have none; the protocol adds five mmap and five munmap calls to each selected CLI')
  assert base.table(raw/run,'native','transfer-audit.csv')==base.table(raw/run,'compiled','transfer-audit.csv')
 for metric,value in [('transfer_participants',participants),('transfer_checks',checks),('transferred_new_files',files),('files_shared_by_different_compiled_versions',mixed_files)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-orphan-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='retained_orphan_report_bytes_equal',value=1)
 initial=raw/'initial-socket-receipt-observed'
 assert gzip.decompress((initial/'native/launch.rc.gz').read_bytes()).strip()==b'230'
 failed=[json.loads(v)for v in gzip.decompress((initial/'compiled/session-0/commands.jsonl.gz').read_bytes()).decode().splitlines()]
 spawned=next(v for v in failed if v['op']=='spawn');assert spawned['wait_status']==230*256 and spawned['reason']=='workload_not_ready'
 for arm in ['native','compiled']:assert base.table(initial,arm,'transfer-participants.csv')==[]
 add(kind='fixture correction',metric='initial_socket_setup_exit',value=230,detail='native and compiled application exit before participants; no socket transfer result claimed; two failed boots retained')
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-transferred-file-views-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
