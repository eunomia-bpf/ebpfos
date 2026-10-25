#!/usr/bin/env python3
"""Check successful exec preserves the child view after failed attempts."""
import argparse,csv,gzip,importlib.util,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
here=Path(__file__).resolve().parent
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('recovered_fork_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('recovered_fork_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination):
 benefit.report(raw,destination,observed='receipt-observed',units=(32,400))
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0])
 for row in rows:
  if row['metric']=='checked_queries':row['metric']='checked_page_reads'
  if row['metric']=='paired_ratio_median':row['detail']=f"paired median completion gain {(1-float(row['value']))*100:.4f}%; 32 matched blocks; 95% paired bootstrap interval"
  row['detail']=row['detail'].replace('whole SQLite pair','whole page-scan and sparse-read pair')
 def add(**values):rows.append({k:values.get(k,'')for k in columns})
 pinned.shared_buffers(raw,add);pinned.pinned_pages(raw,add)
 comparisons=checks=entries=worker_entries=root_entries=followup_entries=fork_entries=grandchild_entries=0
 for label in ['receipt-observed','priced-1','priced-2']:
  root=raw/label;plan=value(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare']);assert value(raw/(label+'-command.json.gz'))['rc']==0
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  positions=value(raw/(label+'-insertions.json.gz'));assert len(positions)==2
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno'])
  native=benefit.table(root,'native','failure-probe.csv');assert len(native)==21 and all(native[i]==native[0]for i in range(0,21,2))and list(native[0].values())==['6','0','8192','8192','12','22','33','44']and list(native[1].keys())==list(native[1].values())and all(native[i]==native[1]for i in range(1,21,2));checks+=66
  stderr=gzip.decompress((root/'compiled/session-0/stderr.gz').read_bytes()).decode()
  lifecycle=list(csv.reader(gzip.decompress((root/'compiled/session-0/workload-lifecycle.csv.gz').read_bytes()).decode().splitlines()));assert not any(v[0]=='cancel-group'for v in lifecycle)
  before=re.findall(r'thread-exec root=(\d+) worker=(\d+) quiet=(\d+) tasks=3',stderr)
  after=re.findall(r'thread-exec-after root=(\d+) worker=(\d+) quiet=(\d+) tasks=1 identity_preserved=1',stderr)
  assert len(before)==len(after)==2 and sorted(before)==sorted(after)
  workers={int(root):(int(worker),int(quiet))for root,worker,quiet in before};assert len(workers)==2
  forks=re.findall(r'thread-exec-fork root=(\d+) child=(\d+) pgrp=(\d+) sid=(\d+) inherited=1',stderr)
  reaped=re.findall(r'thread-exec-fork-reaped root=(\d+) child=(\d+) status=0',stderr)
  assert len(forks)==len(reaped)==2 and all(child==pgrp==sid for root,child,pgrp,sid in forks)
  children={int(root):int(child)for root,child,pgrp,sid in forks};assert set(children)==set(workers)
  assert {(int(root),int(child))for root,child in reaped}==set(children.items())
  failures=re.findall(r'post-exec-failure root=(\d+) child=(\d+) attempt=(\d+) errno=(\d+) retained=1',stderr)
  assert {(int(root),int(child),int(attempt),int(error))for root,child,attempt,error in failures}=={(root,child,attempt,error)for root,child in children.items()for attempt,error in enumerate([2,13,8])}and len(failures)==6
  successes=re.findall(r'post-failure-exec-success root=(\d+) child=(\d+) pgrp=(\d+) sid=(\d+) retained=1',stderr)
  assert len(successes)==2 and all(child==pgrp==sid for root,child,pgrp,sid in successes)and {(int(root),int(child))for root,child,pgrp,sid in successes}==set(children.items())
  nested=re.findall(r'recovered-exec-fork root=(\d+) parent=(\d+) child=(\d+) pgrp=(\d+) sid=(\d+) inherited=1',stderr)
  nested_reaped=re.findall(r'recovered-exec-fork-reaped root=(\d+) parent=(\d+) child=(\d+) status=0',stderr)
  assert len(nested)==len(nested_reaped)==2 and all(parent==pgrp==sid for root,parent,child,pgrp,sid in nested)
  grandchildren={int(root):int(child)for root,parent,child,pgrp,sid in nested};assert set(grandchildren)==set(workers)
  assert {(int(root),int(parent),int(child))for root,parent,child in nested_reaped}=={(root,children[root],child)for root,child in grandchildren.items()}
  assert all(int(parent)==children[int(root)]for root,parent,child,pgrp,sid in nested)
  movements=re.findall(r'regrouped-exec-child root=(\d+) parent=(\d+) child=(\d+) stage=(own|parent|session) pgrp=(\d+) sid=(\d+) retained=1',stderr)
  assert len(movements)==6
  assert {(int(root),int(parent),int(child),stage,int(pgrp),int(sid))for root,parent,child,stage,pgrp,sid in movements}=={(root,children[root],child,stage,children[root]if stage=='parent'else child,child if stage=='session'else children[root])for root,child in grandchildren.items()for stage in ['own','parent','session']}
  for position in positions:
   phase=position['phase'];wanted=3 if phase=='original'else 4
   previous=replies[position['before_command']];status=replies[position['status_command']];execution=replies[position['groups_command']]
   assert {v['version']for v in previous['bindings']}=={wanted}
   assert execution['errno']==execution['workload_errno']==execution['wait_status']==0 and execution['children_drained']is True and execution['differential']['equal']is True and 'failure_rollback'not in execution
   worker,quiet=workers[execution['pid']];child=children[execution['pid']];grandchild=grandchildren[execution['pid']];assert len({worker,quiet,execution['pid'],execution['supervisor_pid'],application,child,grandchild})==7
   assert not any(v[0]=='descendant-reaped'and v[1]in {str(child),str(grandchild)}for v in lifecycle)
   assert status['bindings']==previous['bindings']and status['history_depth']==wanted and status['recovery_pending']is False and status['selection_known']is True
   programs=status['programs'];assert len(programs)==wanted*2 and all(v['resident']is True and v['lookup_errno']==0 for v in programs)
   job=replies[position['job_command']];assert job['pid']==application and job['running']is True and not job['errno']
   probe=replies[position['probe_command']];assert not probe['errno']and probe['children_drained']is True and probe['differential']['equal']is True and len({probe['pid'],probe['supervisor_pid'],application})==3
   for filename in ['groups-'+phase+'.csv','failure-'+phase+'-success.csv']:
    assert benefit.table(root,'compiled',filename)==native;checks+=66
   if label=='receipt-observed':
    counts=benefit.table(root,'compiled','session-0/call-counts-pid.csv');assert not any(v['pid']==str(quiet)for v in counts)
    for pid,tgid,kind in [(worker,execution['pid'],'worker'),(execution['pid'],execution['pid'],'root'),(probe['pid'],probe['pid'],'followup'),(child,child,'fork'),(grandchild,grandchild,'grandchild')]:
     selected=[v for v in counts if v['pid']==str(pid)];assert len(selected)==2
     assert {(v['function'],int(v['version']))for v in selected}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}and all(v['tgid']==str(tgid)and int(v['calls'])>=1 for v in selected)
     actual=sum(int(v['calls'])for v in selected);entries+=actual
     if kind=='worker':worker_entries+=actual
     elif kind=='root':root_entries+=actual
     elif kind=='fork':fork_entries+=actual
     elif kind=='grandchild':grandchild_entries+=actual
     else:followup_entries+=actual
     add(kind='nonleader exec',run=label,cell=phase,metric=kind+'_observed_entries',value=actual,detail='assigned version only; worker TID differs from TGID before exec; root identity includes thread setup and post-exec calls; libc setup calls remain counted')
   offered=replies[position['probe_command']+1];assert offered['op']=='offer_view'and offered['pid']==application and offered['acknowledged']is True and offered['offered_view']['bindings']==previous['bindings']
   add(kind='nonleader exec',run=label,cell=phase,metric='process_group_and_session_moves_preserve_inherited_component_version',value=1,detail=f'worker maps with version {wanted}, exec kills the main/quiet threads, worker adopts the original process ID, only one task remains and both former worker/quiet TIDs return ESRCH; post-exec parent forks a child which creates a new session/group and maps with the inherited version; parent reaps it and confirms ESRCH; child mappings before and after ENOENT/EACCES/ENOEXEC preserve the same version and process identity; a successful child exec then maps with that version and preserves process/session identity; the re-executed child forks a grandchild which keeps the child session/group and assigned version, maps, forms its own process group, rejoins the parent group, creates its own session and maps after each move, then is reaped by its own parent with ESRCH confirmed; parent cleanup and followup match native; application ownership, selection/history and live programs remain intact')
  journal=benefit.table(root,'compiled','session-0/task-journal.csv');assert sum(v['step']=='compose'for v in journal)==4 and sum(v['step']=='select'for v in journal)==5
  join=next(v for v in replies if v['op']=='join');assert not join['errno']and join['pid']==application and join['children_drained']is True
  final=[v for v in replies if v['op']=='status'and 'programs'in v][-1];assert len(final['programs'])==8 and all(v['resident']is False and v['lookup_errno']==-2 for v in final['programs'])
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1];add(kind='executed kernel',run=label,metric='version',value=identities[0])
 assert comparisons==153 and checks==990 and worker_entries>=4 and root_entries>=4 and followup_entries==44 and fork_entries==20 and grandchild_entries==16
 for metric,number in [('nonleader_execs',6),('post_exec_children_reaped',6),('failed_exec_attempts',18),('successful_child_execs_after_failures',6),('grandchildren_locally_reaped',6),('process_group_or_session_moves',18),('observed_grandchild_entries',grandchild_entries),('observed_post_exec_child_entries',fork_entries),('observed_exec_worker_entries',worker_entries),('observed_exec_process_root_entries',root_entries),('observed_exec_followup_entries',followup_entries),('observed_exec_inherited_version_entries',entries),('probe_checks',checks),('native_stdout_comparisons',comparisons),('new_linked_names',0),('all_recorded_kvm_boots',6)]:add(kind='summary',metric=metric,value=number)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-matched-process-benefit-refresh-20261022-01/benefit'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
