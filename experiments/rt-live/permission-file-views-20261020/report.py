#!/usr/bin/env python3
"""Check permission enforcement and retained component versions against native Linux."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('exec_report',Path(__file__).resolve().parents[1]/'exec-file-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base
def report(raw,destination):
 previous.report(raw,destination)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 for row in rows:
  if row['metric']=='retained_fork_application_build_rc':row['metric']='retained_exec_application_build_rc'
 columns=list(rows[0]);participants=checks=faults=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   credentials={v['pid']:v for v in table('cli-credentials.csv')}
   files=table('permission-files.csv');clients=table('permission-clients.csv')
   assert len(files)==count and len(clients)==2*count
   by_file={int(v['sequence']):v for v in files};assert set(by_file)==set(range(count))
   exec_files={int(v['sequence']):v for v in table('exec-files.csv')}
   assert {(int(v['sequence']),int(v['slot']))for v in clients}=={(i,s)for i in range(count)for s in range(2)}
   assert {v['pid']for v in clients}==set(credentials)
   assert len({v['child']for v in clients})==2*count
   assert not {v['child']for v in clients}&set(credentials)
   for sequence,file in by_file.items():
    assert (file['mode'],file['bytes'],file['errors'])==('0','4096','0')
    assert all(file[k]==exec_files[sequence][k]for k in ['device','inode','first0','first1'])
   for v in clients:
    credential=credentials[v['pid']];file=by_file[int(v['sequence'])]
    assert (v['pgrp'],v['uid'])==(credential['pgrp'],credential['uid'])
    assert (v['device'],v['inode'])==(file['device'],file['inode'])
    assert (v['checks'],v['errors'])==('26','0')
    assert [v[k]for k in ['open_errno','map_errno','protect_errno','write_errno','signal']]==['13','13','13','9','11']
   assert table('permission-audit.csv')==[dict(windows=str(count),participants='2',stages='6',errors='0')]
   assert table('permission-file-audit.csv')==[dict(windows=str(count),mode='0',bytes='4096',coordinator_status='0',errors='0')]
   participants+=2*count;checks+=52*count;faults+=2*count
   add(kind='permission shared state',run=run,arm=arm,metric='participants',value=2*count,
       detail='root removes mode bits after both unprivileged opens; fresh opens, shared writable RO-fd mmap and mprotect fail EACCES; RO-fd pwrite fails EBADF; actual RO writes fault SIGSEGV and children are reaped; retained writable descriptors and private copies preserve Linux semantics')
   add(kind='permission shared state',run=run,arm=arm,metric='checks',value=52*count)
   add(kind='permission shared state',run=run,arm=arm,metric='SIGSEGV_children_drained',value=2*count)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv')
    assert not [v for v in counts if v['pid']in {c['child']for c in clients}]
    add(kind='permission shared state',run=run,arm=arm,metric='fault_child_component_calls',value=0,
        detail='fault probes perform no mmap/munmap; CLI and post-exec writer calls remain attributed to the selected version')
  for name in ('permission-audit.csv','permission-file-audit.csv'):assert base.table(raw/run,'native',name)==base.table(raw/run,'compiled',name)
 for metric,value in [('permission_participants',participants),('permission_checks',checks),('permission_SIGSEGV_children_drained',faults)]:add(kind='summary',metric=metric,value=value)
 retained=json.loads(gzip.decompress((raw/'retained-exec-report-command.json.gz').read_bytes()));assert retained['rc']==0 and retained['equal']
 add(kind='fixture composition',metric='retained_exec_report_bytes_equal',value=1)
 initial_path=raw/'initial-application-build-command.json.gz'
 if initial_path.is_file():
  initial=json.loads(gzip.decompress(initial_path.read_bytes()));assert initial['rc']==1
  add(kind='fixture correction',metric='initial_missing_signal_wait_headers_rc',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-permission-file-views-20261020-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
 a=p.parse_args();report(a.raw,a.out)
