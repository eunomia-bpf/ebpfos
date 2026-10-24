#!/usr/bin/env python3
"""Check failure rollback without reclaiming the ready application's views."""
import argparse,csv,gzip,importlib.util,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('rollback_live_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('rollback_live_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
def value(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination):
 benefit.report(raw,destination,observed='receipt-observed',units=(32,400))
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0])
 for row in rows:
  if row['metric']=='checked_queries':row['metric']='checked_page_reads'
  row['detail']=row['detail'].replace('whole SQLite pair','whole page-scan and sparse-read pair')
 def add(**values):rows.append({k:values.get(k,'')for k in columns})
 pinned.shared_buffers(raw,add);pinned.pinned_pages(raw,add)
 comparisons=restored=observed=checks=0
 for label in ['receipt-observed','priced-1','priced-2']:
  root=raw/label;plan=value(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare'])
  receipt=value(raw/(label+'-command.json.gz'));assert receipt['rc']==0
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  commands=[json.loads(v)for v in gzip.decompress((root/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno']);join=next(v for v in replies if v['op']=='join')
  assert join['pid']==application and join['children_drained']is True and not join['errno']
  native=benefit.table(root,'native','rollback-probe.csv');assert len(native)==1 and list(native[0].values())==['6','0','8192','8192','12','22','33','44'];checks+=6
  for insertion in value(raw/(label+'-insertions.json.gz')):
   i=insertion['failed_command'];before=replies[i-1];failed=replies[i];status=replies[insertion['status_command']];job=replies[insertion['job_command']];probe=replies[insertion['probe_command']];again=replies[insertion['republish_command']]
   version=3 if insertion['phase']=='original'else 4;rollback=failed['failure_rollback']
   assert commands[i]['rollback_on_failure']is True and failed['errno']==failed['workload_errno']==-10 and failed['wait_status']==7*256
   assert failed['children_drained']is True and failed['differential']['equal']is True
   assert rollback['op']=='rollback'and rollback['errno']==0 and rollback['selection_known']is True and rollback['recovery_pending']is False
   assert rollback['history_depth']==status['history_depth']==version-1 and rollback['bindings']==status['bindings']
   assert {v['version']for v in status['bindings']}=={version-1}
   assert again['history_depth']==before['history_depth']==version and again['bindings']==before['bindings']
   assert {v['version']for v in again['bindings']}=={version}
   assert all(v['stage']=='resident'and v['applied']is True and not v['errno']for v in again['functions'])
   assert not probe['errno']and probe['children_drained']is True and probe['differential']['equal']is True
   assert job['pid']==application and job['running']is True and not job['errno']
   for child in [failed,probe]:assert len({child['pid'],child['supervisor_pid'],application})==3 and child['retained_offer_leases']==child['released_offer_leases']==0
   offer=replies[insertion['republish_command']+1];assert offer['op']=='offer_view'and offer['pid']==application and offer['acknowledged']is True and offer['offered_view']['bindings']==again['bindings']
   for state,child,wanted in [('failed',failed,version),('restored',probe,version-1)]:
    actual=benefit.table(root,'compiled','rollback-probe-'+insertion['phase']+'-'+state+'.csv');assert actual==native;checks+=6
    if label=='receipt-observed':
     counts=[v for v in benefit.table(root,'compiled','session-0/call-counts-pid.csv')if v['pid']==str(child['pid'])]
     assert len(counts)==2 and {(v['function'],int(v['version']),int(v['calls']))for v in counts}=={('__x64_sys_mmap',wanted,1),('__x64_sys_munmap',wanted,1)}
     assert all(v['tgid']==v['pid']for v in counts);observed+=2
   restored+=1
   add(kind='failure rollback',run=label,cell=insertion['phase'],metric='restored_then_republished',value=1,detail=f'failed_probe_version={version};following_probe_version={version-1};restored_history={status["history_depth"]};application_pid={application};same resident programs republished;application handoff acknowledged;both probe outputs equal separate native Linux')
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1]
  add(kind='executed kernel',run=label,metric='version',value=identities[0])
 assert comparisons==153 and restored==6 and observed==8 and checks==90
 for metric,number in [('automatic_rollbacks',restored),('observed_trial_and_restored_entries',observed),('probe_checks',checks),('native_stdout_comparisons',comparisons),('new_linked_names',0),('all_recorded_kvm_boots',6)]:add(kind='summary',metric=metric,value=number)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-rollback-live-views-20261021-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
