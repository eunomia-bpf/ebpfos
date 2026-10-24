#!/usr/bin/env python3
"""Retiring old producer handles retains independently held application views."""
import argparse,csv,gzip,importlib.util,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('early_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('early_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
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
 comparisons=retirements=checks=entries=0
 for label in ['receipt-observed','priced-1','priced-2']:
  root=raw/label;plan=value(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare']);assert value(raw/(label+'-command.json.gz'))['rc']==0
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  requests=[json.loads(v)for v in gzip.decompress((root/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  positions=value(raw/(label+'-insertions.json.gz'));assert len(positions)==1;position=positions[0]
  before=replies[position['before_command']];committed=replies[position['commit_command']];status=replies[position['status_command']]
  assert before['offered_view']['history']==4 and committed['bindings']==before['offered_view']['bindings']and committed['errno']==0 and committed['history_depth']==0
  assert {v['version']for v in committed['bindings']}=={4}
  early=[]
  for key,first in [('retire_original_command',0),('retire_eager_command',2)]:
   retired=replies[position[key]];assert not retired['errno']and retired['history_depth']==0 and retired['bindings']==committed['bindings']and retired['detached_observers']==0
   assert requests[position[key]]['candidates']=={'__x64_sys_mmap':first,'__x64_sys_munmap':first+1}
   assert len(retired['functions'])==2 and all(v['errno']==0 and v['applied']is True and v['reason']=='retired'and v['stage']=='retirement'for v in retired['functions'])
   assert {v['candidate']for v in retired['retired']}=={first,first+1};early.extend(retired['retired']);retirements+=2
  assert status['bindings']==committed['bindings']and status['history_depth']==0
  programs=status['programs'];assert len(programs)==8 and all(v['lookup_errno']==0 and v['resident']is(v['candidate']>=4)for v in programs)
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno']);job=replies[position['job_command']];assert job['pid']==application and job['running']is True and not job['errno']
  probe=replies[position['probe_command']];assert not probe['errno']and probe['children_drained']is True and probe['differential']['equal']is True and len({probe['pid'],probe['supervisor_pid'],application})==3
  native=benefit.table(root,'native','recovery-probe.csv');assert len(native)==1 and list(native[0].values())==['6','0','8192','8192','12','22','33','44'];assert benefit.table(root,'compiled','early-retirement-probe.csv')==native;checks+=12
  if label=='receipt-observed':
   counts=[v for v in benefit.table(root,'compiled','session-0/call-counts-pid.csv')if v['pid']==str(probe['pid'])]
   assert len(counts)==2 and {(v['function'],int(v['version']),int(v['calls']))for v in counts}=={('__x64_sys_mmap',4,1),('__x64_sys_munmap',4,1)}and all(v['tgid']==v['pid']for v in counts);entries+=2
  unlink=replies[position['probe_command']+1];accepted=replies[position['probe_command']+2];removed=replies[position['probe_command']+3];offer=replies[position['probe_command']+4];join=replies[position['probe_command']+5]
  assert unlink['op']=='unlink'and not unlink['errno']and unlink['bindings']==[]and unlink['history_depth']==1
  assert accepted['op']=='commit'and not accepted['errno']and accepted['history_depth']==0
  assert removed['op']=='retire'and not removed['errno']and len(removed['retired'])==4 and {v['program_id']for v in programs}=={v['program_id']for v in early+removed['retired']}
  assert offer['op']=='offer_view'and offer['pid']==application and offer['acknowledged']is True and offer['offered_view']=={'history':0,'bindings':[]}
  assert join['op']=='join'and not join['errno']and join['pid']==application and join['children_drained']is True
  final=[v for v in replies if v['op']=='status'and 'programs'in v][-1];assert len(final['programs'])==8 and all(v['resident']is False and v['lookup_errno']==-2 for v in final['programs'])
  add(kind='early retirement',run=label,metric='old_producer_handles_closed_before_current_selection_removal',value=4,detail='commit releases undo history; producer handles for versions 1/2 close while application retains their views, program-ID lookups succeed and version 4 remains selected; later application execution uses separately retained physical versions 3/4; final drain retains matching outputs and releases all eight original program IDs')
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1];add(kind='executed kernel',run=label,metric='version',value=identities[0])
 assert comparisons==144 and retirements==12 and checks==36 and entries==2
 for metric,number in [('early_retired_producer_handles',retirements),('observed_current_view_entries',entries),('probe_checks',checks),('native_stdout_comparisons',comparisons),('new_linked_names',0),('all_recorded_kvm_boots',6)]:add(kind='summary',metric=metric,value=number)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-early-retirement-live-views-20261021-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
