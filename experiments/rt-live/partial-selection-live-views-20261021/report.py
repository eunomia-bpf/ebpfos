#!/usr/bin/env python3
"""Check partial resident publication and rollback while application views remain live."""
import argparse,csv,gzip,importlib.util,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.pipeline import check_plan
here=Path(__file__).resolve().parent
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
benefit=load('partial_benefit',here.parent/'process-benefit-20261020/report.py')
pinned=load('partial_pinned',here.parent/'pipe-pinned-pages-views-20261021/report.py')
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
 comparisons=publications=checks=entries=0
 for label in ['receipt-observed','priced-1','priced-2']:
  root=raw/label;plan=value(root/'plan.json.gz');check_plan(plan,root);comparisons+=len(plan['compare']);assert value(raw/(label+'-command.json.gz'))['rc']==0
  replies=[json.loads(v)for v in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
  requests=[json.loads(v)for v in gzip.decompress((root/'session-0-requests.jsonl.gz').read_bytes()).splitlines()]
  positions=value(raw/(label+'-insertions.json.gz'));assert len(positions)==2
  application=next(v['pid']for v in replies if v['op']=='spawn'and not v['errno'])
  native=benefit.table(root,'native','recovery-probe.csv');assert len(native)==1 and list(native[0].values())==['6','0','8192','8192','12','22','33','44'];checks+=6
  for position in positions:
   phase=position['phase'];wanted=3 if phase=='original'else 4
   before=replies[position['before_command']];status=replies[position['status_command']]
   assert {v['version']for v in before['bindings']}=={wanted}
   selected={'__x64_sys_mmap':0 if wanted==3 else 2,'__x64_sys_munmap':4 if wanted==3 else 6}
   index=position['partial_command'];state=replies[index];assert requests[index]['candidates']==selected and requests[index]['require_all']is False
   assert not state['errno']and state['history_depth']==wanted+1 and state['partial']is True and state['selection_known']is True and state['recovery_pending']is False
   outcomes={v['function']:v for v in state['functions']};assert len(outcomes)==2
   accepted=outcomes['__x64_sys_mmap'];refused=outcomes['__x64_sys_munmap']
   assert accepted['applied']is True and accepted['errno']==0 and accepted['stage']=='resident'and accepted['candidate']==selected['__x64_sys_mmap']
   assert refused['applied']is False and refused['errno']==-22 and refused['reason']=='invalid_resident_candidate'and refused['stage']=='selection'
   wanted_mmap=1 if wanted==3 else 2
   expected=[dict(v)for v in before['bindings']]
   for binding in expected:
    if binding['function']=='__x64_sys_mmap':binding.update(candidate=selected['__x64_sys_mmap'],version=wanted_mmap)
   assert state['bindings']==expected and status['bindings']==expected and status['history_depth']==wanted+1
   programs=status['programs'];assert len(programs)==wanted*2 and all(v['resident']is True and v['lookup_errno']==0 for v in programs)
   rollback=replies[position['rollback_command']];restored=replies[position['restored_command']]
   for reply in [rollback,restored]:assert not reply['errno']and reply['bindings']==before['bindings']and reply['history_depth']==wanted
   assert restored['programs']==status['programs'];publications+=1
   job=replies[position['job_command']];assert job['pid']==application and job['running']is True and not job['errno']
   probe=replies[position['probe_command']];assert not probe['errno']and probe['children_drained']is True and probe['differential']['equal']is True and len({probe['pid'],probe['supervisor_pid'],application})==3
   assert benefit.table(root,'compiled','partial-probe-'+phase+'.csv')==native;checks+=6
   if label=='receipt-observed':
    counts=[v for v in benefit.table(root,'compiled','session-0/call-counts-pid.csv')if v['pid']==str(probe['pid'])]
    assert len(counts)==2 and {(v['function'],int(v['version']),int(v['calls']))for v in counts}=={('__x64_sys_mmap',wanted_mmap,1),('__x64_sys_munmap',wanted,1)}and all(v['tgid']==v['pid']for v in counts);entries+=2
   offered=replies[position['restored_command']+1];assert offered['op']=='offer_view'and offered['pid']==application and offered['acknowledged']is True and offered['offered_view']['bindings']==before['bindings']
   add(kind='partial selection',run=label,cell=phase,metric='accepted_entry_and_refused_crossed_handle',value=1,detail=f'mmap version {wanted_mmap} replaces current mmap; crossed munmap handle refuses with EINVAL and munmap remains version {wanted}; probe executes both, then rollback restores the prior selection without adding resident component programs')
  journal=benefit.table(root,'compiled','session-0/task-journal.csv');assert sum(v['step']=='compose'for v in journal)==6 and sum(v['step']=='select'for v in journal)==7
  join=next(v for v in replies if v['op']=='join');assert not join['errno']and join['pid']==application and join['children_drained']is True
  final=[v for v in replies if v['op']=='status'and 'programs'in v][-1];assert len(final['programs'])==8 and all(v['resident']is False and v['lookup_errno']==-2 for v in final['programs'])
  identities=[gzip.decompress((root/arm/'version.gz').read_bytes()).decode().strip()for arm in ['native','compiled']];assert identities[0]==identities[1];add(kind='executed kernel',run=label,metric='version',value=identities[0])
 assert comparisons==147 and publications==6 and checks==54 and entries==4
 for metric,number in [('partial_publication_and_rollback_pairs',publications),('observed_preserved_view_entries',entries),('probe_checks',checks),('native_stdout_comparisons',comparisons),('new_linked_names',0),('all_recorded_kvm_boots',6)]:add(kind='summary',metric=metric,value=number)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-partial-selection-live-views-20261021-01'));p.add_argument('--out',type=Path,default=here/'results.csv');a=p.parse_args();report(a.raw,a.out)
