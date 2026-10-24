#!/usr/bin/env python3
"""Independently check the refused publication and native-only diagnostics."""
from pathlib import Path
import argparse
import csv
import gzip
import io
import json

ROOT=Path(__file__).resolve().parents[3]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def audit(report):
 rows=list(csv.DictReader(report.open()));raws=[ROOT/'results'/n for n in ['wk-priority-link-cost-20261024-01','wk-priority-link-cost-20261024-02','wk-priority-link-observed-20261024-01','wk-priority-link-observed-20261024-02']]
 def one(kind,**keys):
  found=[x for x in rows if x['kind']==kind and all(x[k]==str(v)for k,v in keys.items())];assert len(found)==1;return found[0]
 for i,raw in enumerate(raws,1):assert one('runner',attempt=i)['value']==str(record(raw/'runner-exit.json.gz')['returncode'])
 for x in record(raws[0]/'pipeline/compiled.json.gz'):
  row=one('setup',function=x['function']);assert row['value']==x['stage']and row['detail']==x['diagnostic'].splitlines()[0]
 assert len(record(raws[1]/'pipeline/verified.json.gz'))==2
 for x in record(raws[1]/'pipeline/verified.json.gz'):
  v=x['verdict'];row=one('body',function=x['function']);assert v['admitted']and v['load_verification']=='admitted'and v['load_instructions']==24;assert row['value']=='1'and row['slots']=='24'
 for x in record(raws[1]/'pipeline/prepared.json.gz'):assert x['status']=='emitted'and one('entry',function=x['function'])['value']=='1'
 assert one('setup',metric='stopped_before_KVM')['value']=='1'
 final=raws[-1];commands=[json.loads(l)for l in gzip.decompress((final/'guests/compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
 links=[x for command in commands if command['op']=='link'for x in command['functions']];assert len(links)==2
 for x in links:
  row=one('link',function=x['function']);assert x['errno']==-95 and x['reason']=='execution_context'and x['stage']=='cold_link'and not x['applied']
  assert row['value']=='-95'and row['detail']==x['reason']and row['stage']==x['stage']and row['owner']=='V'and row['applied']=='0'
 images=[];calls=0;rounds=0
 for arm in ['native','compiled']:
  meta=record(final/f'guests/{arm}-command.json.gz');assert '-enable-kvm'in meta['argv'];images.append(meta['image_sha256']);assert one('guest',arm=arm)['value']==images[-1]
  groups=[]
  for group in ['selected','peer']:
   actual=table(final/'guests'/arm/(group+'.csv.gz'));assert len(actual)==4;groups.append(actual[0]['pgrp'])
   for x in actual:
    row=one('native_diagnostic',arm=arm,group=group,round=x['round'])
    for field in ['pid','pgrp','cpu_before','cpu_after','checksum','wall_ns','cpu_ns','errors']:assert row[field]==x[field]
    assert row['value']==x['calls']=='2000'and x['errors']=='0'and x['cpu_before']==x['cpu_after']and x['checksum']=='100000';calls+=int(x['calls']);rounds+=1
  assert groups[0]!=groups[1]
 assert len(set(images))==1 and calls==32000 and rounds==16
 assert table(final/'guests/compiled/session-0/call-counts.csv.gz')==[]and one('observer')['value']=='0'
 for metric,value in [('KVM_attempts',3),('complete_load_admissions',2),('entries_emitted',2),('task_link_refusals',2),('process_versions_installed',0),('diagnostic_native_loop_calls',32000),('new_function_prices',0),('new_agent_decisions',0),('new_credit_ns',0)]:assert one('scope',metric=metric)['value']==str(value)
 assert len(rows)==41 and report.stat().st_size<=1_000_000
 print(dict(KVM_attempts=3,admitted=2,emitted=2,task_refusals=2,native_calls=calls,compiled_prices=0))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();audit(a.report)
