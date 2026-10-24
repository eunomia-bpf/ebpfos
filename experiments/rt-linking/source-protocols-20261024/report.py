#!/usr/bin/env python3
"""Extract the tested Linux-library-contract scope and raw execution checks."""
import argparse
import csv
import gzip
import json
from pathlib import Path
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,default=Path('results/rt-source-protocols-20261024-01'));p.add_argument('--out',type=Path,default=Path(__file__).parent);a=p.parse_args();root=a.raw/'kvm-2/runtime/object-link';summary=[]
 assert gzip.open(root/'controller.rc.gz','rt').read().strip()=='0'
 assert all(gzip.open(root/(name+'.gz'),'rt').read().strip()=='tsc' for name in ['clock-before','clock-after'])
 assert not any(word in gzip.open(root/'kernel.log.gz','rt').read() for word in ['BUG:','WARNING:','Oops:'])
 manifest=json.loads(gzip.open(a.raw/'source-readback/manifest.json.gz','rt').read())
 for name in manifest:
  if name in ['baseline','noop-baseline','unknown-call']:continue
  assert gzip.decompress((a.raw/'source-readback'/(name+'.c.gz')).read_bytes())==gzip.decompress((a.raw/'build'/('kernel-ebpfos-protocol_'+name.replace('-','_')+'.c.gz')).read_bytes())
 assert gzip.decompress((a.raw/'source-readback/baseline.c.gz').read_bytes())==gzip.decompress((a.raw/'build/global-null-lseek.c.gz').read_bytes())
 assert gzip.decompress((a.raw/'source-readback/reader-source.cpp.gz').read_bytes())==Path('tools/componentizer/link_compat/source_effects.cpp').read_bytes()
 contract=json.loads(gzip.open(a.raw/'kvm-2/runtime/source-effect-0.json.gz','rt').read())
 assert contract['primitive_contracts']=='stock-linux' and contract['complete']
 primitive=[e for b in contract['definitions']['$entry']['blocks'] for e in b['events'] if e['kind']=='linux_primitive']
 assert len(primitive)==6 and all('implementation' in e for e in primitive)
 assert contract==json.loads(gzip.open(a.raw/'source-readback/baseline.json.gz','rt').read())
 mem=gzip.open(a.raw/'build/drivers-char-mem.c.gz','rt').read();baseline=gzip.open(a.raw/'source-readback/baseline.c.gz','rt').read().split('loff_t null_lseek(',1)[1].strip();assert 'static loff_t null_lseek('+baseline in mem
 events=[json.loads(line) for line in gzip.open(root/'object-session.jsonl.gz','rt')];prepared=[e for e in events if e['op']=='prepare'];good=[e for e in prepared if not e['errno']];bad=[e for e in prepared if e['errno']]
 assert len(good)==2 and len(bad)==10 and [e['compared_versions'] for e in good]==[2,4]
 assert all(e['kernel_publications']==1 and e['descriptor']>=0 for e in good)
 assert all(e['kernel_publications']==0 and e['descriptor']==-1 and e['resident_views']==2 for e in bad)
 assert [e['errno'] for e in bad]==[-91]*8+[-95,-91]
 assert all(e['children_drained'] and not e['errno'] for e in events if e['op']=='join')
 owners=[e['owner_pid'] for e in events if e['op']=='spawn'];assert len(set(owners))==2
 samples=[];spans=[];calls=0;contexts=[]
 for name,version in [('group-seven',7),('group-nine',9)]:
  rows=list(csv.DictReader(gzip.open(root/(name+'.csv.gz'),'rt')));assert len(rows)==18 and not any(int(row['errors']) for row in rows)
  assert all(int(row['result'])==version for row in rows)
  stream=[row for row in rows if row['phase']=='co-running'];assert len(stream)==16
  spans.append((min(int(row['begin_ns']) for row in stream),max(int(row['end_ns']) for row in stream)))
  context=next(row for row in rows if row['phase']=='context');assert context['position']==context['worker_new']==context['worker_mm']==context['irq_result']=='0' and context['irq_hard']=='1'
  for kind in ['worker','irq']:
   assert int(context[kind+'_refs_before'])>0
   assert context[kind+'_refs_before']==context[kind+'_refs_after']
   assert context[kind+'_preempt_before']==context[kind+'_preempt_after']
   contexts.append(dict(domain=kind,version=version,references_before=context[kind+'_refs_before'],references_after=context[kind+'_refs_after'],preempt_before=context[kind+'_preempt_before'],preempt_after=context[kind+'_preempt_after'],result=context['result'] if kind=='worker' else context['irq_result']))
  calls+=sum(int(row['calls']) for row in rows);samples += rows
 overlap=min(end for begin,end in spans)-max(begin for begin,end in spans)
 assert len({row['pgrp'] for row in samples})==2 and overlap>0 and calls==131080
 summary += [('kvm-2','compatible_two_export_batches',len(good),'Two changed native seek versions; noop member prepared but not called by this file'),('kvm-2','incompatible_proposals_refused',len(bad),'Field write;lock address/order/presence;RCU/reference presence/balance;assembly;bad last member'),('kvm-2','kernel_publications_from_refusals',0,'Every refusal preserves two resident views'),('kvm-2','checked_private_calls',calls,'Includes worker and inherited file; native bodies are trusted'),('kvm-2','co_running_overlap_ns',overlap,'Observed spans overlap; no cost measurement'),('kvm-2','balanced_worker_and_irq_snapshots',len(contexts),'Reference and preempt counts equal before/after each operation')]
 for label,expected,file in [('source-readback',24,'controls.csv'),('shared-final',17,'controls.csv'),('strict-final',23,'results.csv')]:
  rows=list(csv.DictReader((a.raw/label/file).open()));rows=[row for row in rows if row.get('kind','host_control')=='host_control'];assert len(rows)==expected
  summary.append((label,'host_controls',len(rows),'Compiler diagnostics only; not KVM execution'))
 before=json.loads(gzip.open(a.raw/'primitive-body-omission-before.json.gz','rt').read());assert before['verdict']['allowed']
 after=json.loads(gzip.open(a.raw/'source-readback/primitive-body-change.json.gz','rt').read());reference=json.loads(gzip.open(a.raw/'source-readback/baseline.json.gz','rt').read());assert after['complete'] and reference!=after
 summary += [('scope','primitive_implementations','library_contracts_and_body_equality','Source-derived calls/resources/order; available inline/helper IR compared; out-of-line implementations trusted; no primitive algorithm proof'),('scope','global_seek_source','diagnostic_change','Global null_lseek also uses the tested lock/RCU/reference protocol; original Linux version is not the baseline here'),('scope','registry','session_only','Unrelated publishers and cross-session discovery remain open'),('initial','host_metadata_assertion',134,'DINodeArray annotation iteration; corrected with raw MDNode tuple operands'),('initial','primitive_body_omission','fixed','Body-only store initially omitted; available primitive/helper IR now retained and changed store refuses'),('kvm-1','credit','diagnostic_only','Initial library summary omitted inline-body changes; corrected reader rerun is kvm-2')]
 for name,rows in [('samples.csv',samples),('contexts.csv',contexts),('bindings.csv',[{key:e[key] for key in ['name','errno','reason','compared_versions','kernel_publications','resident_views']} for e in prepared])]:
  with (a.out/name).open('w') as f:
   writer=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 with (a.out/'controls.csv').open('w') as f:f.write((a.raw/'source-readback/controls.csv').read_text())
 with (a.out/'results.csv').open('w') as f:
  writer=csv.writer(f,lineterminator='\n');writer.writerow(['run','metric','value','scope']);writer.writerows(summary)
 print('KVM protocols pass:131080 private calls;10 refused proposals;0 partial publications;64 host controls',flush=True)
if __name__=='__main__':main()
