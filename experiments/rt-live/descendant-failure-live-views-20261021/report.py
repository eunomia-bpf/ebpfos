#!/usr/bin/env python3
"""A successful leader cannot conceal a failed adopted child after exec."""
import argparse,csv,gzip,importlib.util,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan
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
 comparisons=failures=checks=entries=orphans=child_entries=0
 for label in ['receipt-observed','priced-1','priced-2']:
  root=raw/label;plan=value(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare']);assert value(raw/(label+'-command.json.gz'))['rc']==0
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  requests=[json.loads(v)for v in gzip.decompress((root/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  positions=value(raw/(label+'-insertions.json.gz'));assert len(positions)==2
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno'])
  native=benefit.table(root,'native','failure-probe.csv');assert len(native)==3 and native[0]==native[2]and list(native[0].values())==['6','0','8192','8192','12','22','33','44']and list(native[1].keys())==list(native[1].values());checks+=12
  stderr=gzip.decompress((root/'compiled/session-0/stderr.gz').read_bytes()).decode()
  lifecycle=list(csv.reader(gzip.decompress((root/'compiled/session-0/workload-lifecycle.csv.gz').read_bytes()).decode().splitlines()));assert not any(v[0]=='cancel-group'for v in lifecycle)
  trace=re.findall(r'orphan parent=(\d+) child=(\d+) adopter=(\d+) pgrp=(\d+) sid=(\d+) exec=1',stderr);assert len(trace)==4 and all(child==pgrp==sid for parent,child,adopter,pgrp,sid in trace)
  lineage={int(parent):(int(child),int(adopter))for parent,child,adopter,pgrp,sid in trace};assert len(lineage)==4
  for position in positions:
   phase=position['phase'];wanted=3 if phase=='original'else 4
   before=replies[position['before_command']];status=replies[position['status_command']]
   assert {v['version']for v in before['bindings']}=={wanted}
   for key in ['implicit_command','explicit_command']:
    index=position[key];state=replies[index];request=requests[index]
    assert request['expect_errno']==-10
    if key=='implicit_command':assert 'rollback_on_failure'not in request
    else:assert request['rollback_on_failure']is False
    assert state['errno']==-10 and state['wait_status']==0 and state['children_drained']is True and state['differential']['equal']is True
    assert 'failure_rollback'not in state;failures+=1
    child,adopter=lineage[state['pid']];assert adopter==state['supervisor_pid']and len({child,adopter,state['pid'],application})==4;orphans+=1
    assert any(v[0]=='descendant-reaped'and v[1]==str(child)and v[2:] ==['1792','0']for v in lifecycle)
   assert status['bindings']==before['bindings']and status['history_depth']==wanted and status['recovery_pending']is False and status['selection_known']is True
   programs=status['programs'];assert len(programs)==wanted*2 and all(v['resident']is True and v['lookup_errno']==0 for v in programs)
   job=replies[position['job_command']];assert job['pid']==application and job['running']is True and not job['errno']
   probe=replies[position['probe_command']];assert not probe['errno']and probe['children_drained']is True and probe['differential']['equal']is True and len({probe['pid'],probe['supervisor_pid'],application})==3
   for key,state in [('implicit_command','implicit'),('explicit_command','explicit'),('probe_command','success')]:
    execution=replies[position[key]];assert len({execution['pid'],execution['supervisor_pid'],application})==3
    assert benefit.table(root,'compiled','failure-'+phase+'-'+state+'.csv')==native;checks+=12
    if label=='receipt-observed':
     counts=[v for v in benefit.table(root,'compiled','session-0/call-counts-pid.csv')if v['pid']==str(execution['pid'])]
     calls=2 if state=='success'else 1
     assert len(counts)==2 and {(v['function'],int(v['version']),int(v['calls']))for v in counts}=={('__x64_sys_mmap',wanted,calls),('__x64_sys_munmap',wanted,calls)}and all(v['tgid']==v['pid']for v in counts);entries+=2*calls
     if state!='success':
      child,_=lineage[execution['pid']];counts=[v for v in benefit.table(root,'compiled','session-0/call-counts-pid.csv')if v['pid']==str(child)]
      assert len(counts)==2 and {(v['function'],int(v['version']),int(v['calls']))for v in counts}=={('__x64_sys_mmap',wanted,1),('__x64_sys_munmap',wanted,1)}and all(v['tgid']==v['pid']for v in counts);entries+=2;child_entries+=2
   offered=replies[position['probe_command']+1];assert offered['op']=='offer_view'and offered['pid']==application and offered['acknowledged']is True and offered['offered_view']['bindings']==before['bindings']
   add(kind='failed workload',run=label,cell=phase,metric='failed_workloads_without_requested_rollback',value=2,detail=f'parent exits 0 after mapping work; its child creates a new session/process group, waits for reparenting, executes a fresh image and exits 7 after completing the same mapping work; both outputs match native; isolated supervisor adopts and drains the child; absent and false rollback options produce no undo; selection/history remain version {wanted}, which a successful probe executes before application handoff')
  journal=benefit.table(root,'compiled','session-0/task-journal.csv');assert sum(v['step']=='compose'for v in journal)==4 and sum(v['step']=='select'for v in journal)==5
  join=next(v for v in replies if v['op']=='join');assert not join['errno']and join['pid']==application and join['children_drained']is True
  final=[v for v in replies if v['op']=='status'and 'programs'in v][-1];assert len(final['programs'])==8 and all(v['resident']is False and v['lookup_errno']==-2 for v in final['programs'])
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1];add(kind='executed kernel',run=label,metric='version',value=identities[0])
 assert comparisons==159 and failures==12 and checks==252 and entries==24 and orphans==12 and child_entries==8
 for metric,number in [('successful_leaders_with_failed_descendants',failures),('failed_descendants_after_exec',orphans),('orphan_descendants_drained',orphans),('observed_orphan_entries',child_entries),('failed_workloads_without_rollback',failures),('observed_preserved_view_entries',entries),('probe_checks',checks),('native_stdout_comparisons',comparisons),('new_linked_names',0),('all_recorded_kvm_boots',6)]:add(kind='summary',metric=metric,value=number)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-descendant-failure-live-views-20261021-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
