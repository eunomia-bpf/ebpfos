#!/usr/bin/env python3
"""Detach old observers while application view leases retain their programs."""
import argparse,csv,gzip,importlib.util,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('release_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('release_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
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
 comparisons=detachments=retries=checks=0;immediate_samples=0;corrected_samples=0
 labels=['receipt-observed','priced-1','priced-2']
 if(raw/'checked/receipt-observed').is_dir():labels.append('checked/receipt-observed')
 for label in labels:
  root=raw/label;plan=value(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare']);assert value(raw/(label+'-command.json.gz'))['rc']==0
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  requests=[json.loads(v)for v in gzip.decompress((root/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  positions=value(raw/(label+'-insertions.json.gz'));assert len(positions)==1;position=positions[0]
  before=replies[position['before_command']];status=replies[position['status_command']]
  assert before['op']=='retire'and not before['errno']and before['history_depth']==0 and before['bindings']==[]and len(before['retired'])==8
  for key,first in [('detach_original_command',0),('detach_eager_command',2),('retry_original_command',0),('retry_eager_command',2)]:
   reply=replies[position[key]];assert not reply['errno']and reply['history_depth']==0 and reply['bindings']==[]and reply['retired']==[]
   assert requests[position[key]]['candidates']=={'__x64_sys_mmap':first,'__x64_sys_munmap':first+1}and requests[position[key]]['keep_observer']is False
   assert len(reply['functions'])==2 and all(not v['applied']and v['errno']==0 and v['reason']=='already_retired'and v['stage']=='retirement'for v in reply['functions'])
   expected=2 if label.endswith('receipt-observed')and key.startswith('detach_')else 0
   assert reply['detached_observers']==expected;detachments+=expected
   if key.startswith('retry_'):retries+=1
  assert status['bindings']==[]and status['history_depth']==0
  programs=status['programs'];assert len(programs)==8 and all(v['lookup_errno']==0 and v['resident']is False for v in programs)
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno']);job=replies[position['job_command']];assert job['pid']==application and job['running']is True and not job['errno']
  probe=replies[position['probe_command']];assert not probe['errno']and probe['children_drained']is True and probe['differential']['equal']is True and len({probe['pid'],probe['supervisor_pid'],application})==3
  native=benefit.table(root,'native','recovery-probe.csv');assert len(native)==1 and list(native[0].values())==['6','0','8192','8192','12','22','33','44'];assert benefit.table(root,'compiled','observer-release-probe.csv')==native;checks+=12
  if label.endswith('receipt-observed'):
   counts=[v for v in benefit.table(root,'compiled','session-0/call-counts-pid.csv')if v['pid']==str(probe['pid'])];assert not counts
  offer=replies[position['probe_command']+1];join=replies[position['probe_command']+2]
  assert offer['op']=='offer_view'and offer['pid']==application and offer['acknowledged']is True and offer['offered_view']=={'history':0,'bindings':[]}
  assert join['op']=='join'and not join['errno']and join['pid']==application and join['children_drained']is True
  drained=replies[position['drained_command']];assert drained['op']=='status'and not drained['errno']and len(drained['programs'])==8
  request=requests[position['drained_command']]
  if request.get('lifetime_wait_ms')==5000:
   corrected_samples+=1
   for item in drained['programs']:
    expected=0 if label.endswith('receipt-observed')and item['version']in [3,4]else -2
    assert item['resident']is False and item['lookup_errno']==expected
   add(kind='observer release',run=label,metric='corrected_post_drain_polls',value=drained['lifetime_polls'],detail='requested lifetime_wait_ms=5000; older versions 1/2 disappear while executed versions 3/4 remain held by observed-run counters only')
  else:
   assert request.get('wait_ms')==5000 and 'lifetime_wait_ms'not in request and drained['lifetime_polls']==1;immediate_samples+=1
   add(kind='fixture counterexample',run=label,metric='immediate_remaining_program_ids',value=sum(not v['lookup_errno']for v in drained['programs']),detail='wrong wait_ms option was ignored, so this single sample is not a polling result or a leak verdict; corrected source uses lifetime_wait_ms and a fresh observed pair')
  final=[v for v in replies if v['op']=='status'and 'programs'in v][-1];assert len(final['programs'])==8 and all(v['resident']is False and v['lookup_errno']==-2 for v in final['programs'])
  add(kind='observer release',run=label,metric='older_programs_retained_only_until_application_drain',value=4,detail='retired producer handles and old observers are gone; application leases keep older versions 1/2 available, post-drain polling is checked separately; observed versions 3/4 remain held by their counters; repeated observer removal is harmless')
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1];add(kind='executed kernel',run=label,metric='version',value=identities[0])
 assert comparisons==48*len(labels) and detachments==4*sum(label.endswith('receipt-observed')for label in labels) and retries==2*len(labels) and checks==12*len(labels)
 assert corrected_samples and (not immediate_samples or 'checked/receipt-observed'in labels)
 for metric,number in [('detached_old_observers',detachments),('idempotent_observer_removal_requests',retries),('probe_checks',checks),('native_stdout_comparisons',comparisons),('new_linked_names',0),('all_recorded_kvm_boots',2*len(labels)),('immediate_samples_with_ignored_wait_option',immediate_samples),('corrected_post_drain_samples',corrected_samples)]:add(kind='summary',metric=metric,value=number)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-observer-release-live-views-20261021-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
