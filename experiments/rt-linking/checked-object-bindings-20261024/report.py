#!/usr/bin/env python3
"""Read checked RT sessions, real file-state checks and retained refusals."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-checked-object-bindings-20261024-01'));p.add_argument('--out',type=Path,default=Path(__file__).parent);a=p.parse_args();summary=[];samples=[];sessions=[]
 for name in ['return-seven','return-nine','different-value','different-field','linux-refcount-added','linux-lock-added','linux-rcu-added','noop-good','noop-bad']:
  native=a.raw/'shared-file-build'/('kernel-ebpfos-checked_'+name.replace('-','_')+'.c.gz')
  source=a.raw/'source-checked'/(name+'.c.gz')
  assert gzip.decompress(native.read_bytes())==gzip.decompress(source.read_bytes()),name
 for label in ['automatic-1','automatic-2']:
  root=a.raw/label/'runtime/object-link'
  assert gzip.open(root/'controller.rc.gz','rt').read().strip()=='0'
  assert all(gzip.open(root/(name+'.gz'),'rt').read().strip()=='tsc' for name in ['clock-before','clock-after'])
  assert not any(word in gzip.open(root/'kernel.log.gz','rt').read() for word in ['BUG:','WARNING:','Oops:'])
  events=[json.loads(line) for line in gzip.open(root/'object-session.jsonl.gz','rt')]
  prepared=[e for e in events if e['op']=='prepare'];good=[e for e in prepared if not e['errno']];bad=[e for e in prepared if e['errno']]
  assert len(good)==2 and len(bad)==6
  assert [e['compared_versions'] for e in good]==[2,4]
  assert all(e['kernel_publications']==1 and e['descriptor']>=0 for e in good)
  assert all(e['kernel_publications']==0 and e['descriptor']==-1 and e['resident_views']==2 for e in bad)
  assert [e['errno'] for e in bad]==[-91,-91,-95,-95,-95,-91]
  assert all(e.get('children_drained') and not e['errno'] for e in events if e['op']=='join')
  owners=[e['owner_pid'] for e in events if e['op']=='spawn'];assert len(set(owners))==2
  spans=[];calls=0;groups=set()
  for name,version in [('group-seven',7),('group-nine',9)]:
   rows=list(csv.DictReader(gzip.open(root/(name+'.csv.gz'),'rt')))
   assert len(rows)==18 and not any(int(row['errors']) for row in rows)
   assert all(int(row['result'])==version for row in rows)
   stream=[row for row in rows if row['phase']=='co-running'];assert len(stream)==16
   spans.append((min(int(row['begin_ns']) for row in stream),max(int(row['end_ns']) for row in stream)))
   context=next(row for row in rows if row['phase']=='context')
   assert context['position']==context['worker_new']==context['worker_mm']==context['irq_result']=='0' and context['irq_hard']=='1'
   calls+=sum(int(row['calls']) for row in rows);groups.update(row['pgrp'] for row in rows)
   samples += [dict(run=label,**row) for row in rows]
  overlap=min(end for begin,end in spans)-max(begin for begin,end in spans)
  assert len(groups)==2 and overlap>0 and calls==131080
  for event in prepared:sessions.append(dict(run=label,name=event['name'],errno=event['errno'],reason=event['reason'],compared_versions=event['compared_versions'],kernel_publications=event['kernel_publications'],resident_views=event['resident_views']))
  summary += [(label,'controller_exit',0,'KVM; native bodies trusted, BPF manager only verified'),(label,'compatible_two_export_batches',2,'Four native members prepared; noop member retained but not called by /dev/zero'),(label,'incompatible_proposals_refused',6,'Changed value;changed field;unknown Linux reference/lock/RCU;bad final batch member'),(label,'kernel_publications_for_refusals',0,'No partial file view publication'),(label,'checked_private_calls',calls,'Includes inherited file and worker; both process groups'),(label,'co_running_overlap_ns',overlap,'Observed streaming spans overlap'),(label,'shared_file_position',0,'Worker private version and hard-interrupt global entry use the same file state'),(label,'worker_private_results','7;9','Existing object operations survive clearing task selection'),(label,'worker_new_file_and_irq_global_results','0;0','Worker new file global; IRQ calls global entry while task selection is private')]
 for label,expected in [('source-checked',11),('shared-final',17),('strict-regression',23)]:
  path=a.raw/label/('results.csv' if label=='strict-regression' else 'controls.csv')
  rows=list(csv.DictReader(path.open()));rows=[row for row in rows if row.get('kind','host_control')=='host_control'];assert len(rows)==expected,(label,len(rows));summary.append((label,'host_controls',expected,'Source analysis; no additional KVM credit'))
 summary += [('second-run','controller_exit',1,'Workloads match but shared subreaper steals peer leaders; retained failed boot'),('first-run','failure','controller_include','Host controller missing JSON include; no KVM credit'),('source','failure','nonexistent_field','Initial f_version control failed compilation; corrected to actual f_flags'),('build','failure','workload_indentation','Host warning refused before execution; retained'),('scope','registry','session_only','Global baseline and all session versions retained until all owned processes drain; unrelated publishers are not discovered'),('scope','native_source_trust','trusted_inputs','Framework derives reports from source IR supplied for the image-resident native bodies; not a body/source identity proof'),('scope','Linux_lock_RCU_refcount_support','unresolved','Real additions refuse on unknown assembly or external callees; no general protocol inference claimed'),('scope','net_RAM_and_per_call_cost','unmeasured','Previous global-fix and 3730-byte callee-copy accounting remain separate')]
 for name,rows in [('samples.csv',samples),('bindings.csv',sessions)]:
  with (a.out/name).open('w') as f:
   writer=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 with (a.out/'results.csv').open('w') as f:
  writer=csv.writer(f,lineterminator='\n');writer.writerow(['run','metric','value','scope']);writer.writerows(summary)
 print('Two source-checked KVM sessions pass:262160 private calls,12 refused proposals,0 partial publications;51 host controls')
if __name__=='__main__':main()
