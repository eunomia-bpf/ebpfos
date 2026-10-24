#!/usr/bin/env python3
"""Keep component versions through a fork after repeated adoption."""
import argparse,csv,gzip,importlib.util,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('failure_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('failure_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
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
 comparisons=checks=entries=orphans=leaf_entries=fork_entries=probe_entries=0
 for label in ['receipt-observed','priced-1','priced-2']:
  root=raw/label;plan=value(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare']);assert value(raw/(label+'-command.json.gz'))['rc']==0
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  positions=value(raw/(label+'-insertions.json.gz'));assert len(positions)==2
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno'])
  native=benefit.table(root,'native','failure-probe.csv');assert len(native)==3 and native[0]==native[2]and list(native[0].values())==['6','0','8192','8192','12','22','33','44']and list(native[1].keys())==list(native[1].values());checks+=12
  stderr=gzip.decompress((root/'compiled/session-0/stderr.gz').read_bytes()).decode()
  lifecycle=list(csv.reader(gzip.decompress((root/'compiled/session-0/workload-lifecycle.csv.gz').read_bytes()).decode().splitlines()));assert not any(v[0]=='cancel-group'for v in lifecycle)
  middle=re.findall(r'middle root=(\d+) middle=(\d+) leaf=(\d+)',stderr)
  leaf=re.findall(r'nested root=(\d+) middle=(\d+) leaf=(\d+) adopter=(\d+) pgrp=(\d+) sid=(\d+) roots_gone=1 exec=1',stderr)
  assert len(middle)==len(leaf)==2
  lineage={int(root):(int(parent),int(child))for root,parent,child in middle};assert len(lineage)==2
  remaining={int(root):(int(parent),int(child),int(adopter))for root,parent,child,adopter,pgrp,sid in leaf};assert len(remaining)==2
  assert all(child==pgrp==sid for root,parent,child,adopter,pgrp,sid in leaf)
  forked=re.findall(r'forked parent=(\d+) child=(\d+) adopter=(\d+) pgrp=(\d+) sid=(\d+) ancestors_gone=1 parent_gone=1',stderr)
  assert len(forked)==2 and all(parent!=adopter and child==pgrp==sid for parent,child,adopter,pgrp,sid in forked)
  descendants={int(parent):(int(child),int(adopter))for parent,child,adopter,pgrp,sid in forked};assert len(descendants)==2
  later=re.findall(r'later parent=(\d+) child=(\d+) adopter=(\d+) pgrp=(\d+) sid=(\d+) repeated_adoption=1',stderr)
  local_reaps=re.findall(r'later-reaped parent=(\d+) child=(\d+) status=0',stderr)
  assert len(later)==len(local_reaps)==2 and all(parent==adopter and child==pgrp==sid for parent,child,adopter,pgrp,sid in later)
  latest={int(parent):int(child)for parent,child,adopter,pgrp,sid in later};assert len(latest)==2
  assert {(int(parent),int(child))for parent,child in local_reaps}==set(latest.items())
  for position in positions:
   phase=position['phase'];wanted=3 if phase=='original'else 4
   before=replies[position['before_command']];status=replies[position['status_command']];execution=replies[position['groups_command']]
   assert {v['version']for v in before['bindings']}=={wanted}
   assert execution['errno']==execution['workload_errno']==execution['wait_status']==0 and execution['children_drained']is True and execution['differential']['equal']is True and 'failure_rollback'not in execution
   parent,child=lineage[execution['pid']];other_parent,other_child,adopter=remaining[execution['pid']]
   assert(parent,child)==(other_parent,other_child)and adopter==execution['supervisor_pid']and len({parent,child,adopter,execution['pid'],application})==5;orphans+=3
   fork,fork_adopter=descendants[child];assert fork_adopter==adopter and len({parent,child,fork,adopter,execution['pid'],application})==6
   for pid in [parent,child,fork]:assert any(v[0]=='descendant-reaped'and v[1]==str(pid)and v[2:]==['0','0']for v in lifecycle)
   newest=latest[fork];assert len({parent,child,fork,newest,adopter,execution['pid'],application})==7
   assert not any(v[0]=='descendant-reaped'and v[1]==str(newest)for v in lifecycle)
   assert status['bindings']==before['bindings']and status['history_depth']==wanted and status['recovery_pending']is False and status['selection_known']is True
   programs=status['programs'];assert len(programs)==wanted*2 and all(v['resident']is True and v['lookup_errno']==0 for v in programs)
   job=replies[position['job_command']];assert job['pid']==application and job['running']is True and not job['errno']
   probe=replies[position['probe_command']];assert not probe['errno']and probe['children_drained']is True and probe['differential']['equal']is True and len({probe['pid'],probe['supervisor_pid'],application})==3
   for filename in ['groups-'+phase+'.csv','failure-'+phase+'-success.csv']:
    assert benefit.table(root,'compiled',filename)==native;checks+=12
   if label=='receipt-observed':
    counts=benefit.table(root,'compiled','session-0/call-counts-pid.csv')
    assert not any(v['pid']in {str(execution['pid']),str(parent),str(fork)}for v in counts)
    for pid,calls,kind in [(child,1,'leaf'),(newest,1,'fork'),(probe['pid'],2,'probe')]:
     selected=[v for v in counts if v['pid']==str(pid)]
     assert len(selected)==2 and {(v['function'],int(v['version']),int(v['calls']))for v in selected}=={('__x64_sys_mmap',wanted,calls),('__x64_sys_munmap',wanted,calls)}and all(v['tgid']==v['pid']for v in selected);entries+=2*calls
     if kind=='leaf':leaf_entries+=2*calls
     elif kind=='fork':fork_entries+=2*calls
     else:probe_entries+=2*calls
   offered=replies[position['probe_command']+1];assert offered['op']=='offer_view'and offered['pid']==application and offered['acknowledged']is True and offered['offered_view']['bindings']==before['bindings']
   add(kind='fork after repeated adoption',run=label,cell=phase,metric='newest_child_inherits_version_after_repeated_adoption',value=1,detail=f'grandchild execs, waits for both ancestors to be reaped, maps once with inherited version {wanted} and forks; its child waits for that parent to be reaped too, then forks a final child which creates a distinct session/group and maps once in the inherited version; the twice-adopted parent waits/reaps its new child; the supervisor drains all three adopted descendants; application ownership and selection/history remain intact')
  journal=benefit.table(root,'compiled','session-0/task-journal.csv');assert sum(v['step']=='compose'for v in journal)==4 and sum(v['step']=='select'for v in journal)==5
  join=next(v for v in replies if v['op']=='join');assert not join['errno']and join['pid']==application and join['children_drained']is True
  final=[v for v in replies if v['op']=='status'and 'programs'in v][-1];assert len(final['programs'])==8 and all(v['resident']is False and v['lookup_errno']==-2 for v in final['programs'])
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1];add(kind='executed kernel',run=label,metric='version',value=identities[0])
 assert comparisons==153 and checks==180 and entries==16 and orphans==18 and leaf_entries==fork_entries==4 and probe_entries==8
 for metric,number in [('new_children_after_repeated_parent_adoption',6),('adopted_descendants_drained',orphans),('observed_adopted_parent_entries',leaf_entries),('observed_latest_child_entries',fork_entries),('observed_followup_entries',probe_entries),('observed_inherited_version_entries',entries),('probe_checks',checks),('native_stdout_comparisons',comparisons),('new_linked_names',0),('all_recorded_kvm_boots',6)]:add(kind='summary',metric=metric,value=number)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-repeated-adoption-fork-live-views-20261021-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
