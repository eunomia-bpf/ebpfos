#!/usr/bin/env python3
"""Retain the refused priority-call control without pricing native execution as BPF."""
from pathlib import Path
import argparse
import csv
import gzip
import io
import json

ROOT=Path(__file__).resolve().parents[3]
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def render(out):
 rows=[]
 def add(kind,source,**values):rows.append(dict(kind=kind,source=str(source),**values))
 attempts=[ROOT/'results'/n for n in ['wk-priority-link-cost-20261024-01','wk-priority-link-cost-20261024-02','wk-priority-link-observed-20261024-01','wk-priority-link-observed-20261024-02']]
 for index,raw in enumerate(attempts,1):add('runner',raw,attempt=index,metric='returncode',value=read(raw/'runner-exit.json.gz')['returncode'])
 for x in read(attempts[0]/'pipeline/compiled.json.gz'):add('setup',attempts[0],function=x['function'],metric='compiler_stage',value=x['stage'],detail=x['diagnostic'].splitlines()[0])
 for x in read(attempts[1]/'pipeline/verified.json.gz'):
  v=x['verdict'];add('body',attempts[1],function=x['function'],metric='complete_load_admitted',value=int(v['admitted']and v['load_verification']=='admitted'),slots=v['load_instructions'])
 for x in read(attempts[1]/'pipeline/prepared.json.gz'):add('entry',attempts[1],function=x['function'],metric='emitted',value=int(x['status']=='emitted'))
 add('setup',attempts[2],metric='stopped_before_KVM',value=1,detail='retired shared inputs.zip; use retained owned managers and rebuild the common observer')
 final=attempts[-1];commands=[json.loads(l)for l in gzip.decompress((final/'guests/compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
 for command in commands:
  if command['op']=='link':
   for x in command['functions']:add('link',final,function=x['function'],metric='errno',value=x['errno'],detail=x['reason'],stage=x['stage'],owner='V',applied=int(x['applied']))
 for arm in ['native','compiled']:
  meta=read(final/f'guests/{arm}-command.json.gz');add('guest',final,arm=arm,metric='image_sha256',value=meta['image_sha256'])
  for group in ['selected','peer']:
   data=list(csv.DictReader(io.StringIO(gzip.decompress((final/'guests'/arm/(group+'.csv.gz')).read_bytes()).decode())))
   for x in data:add('native_diagnostic',final,arm=arm,group=group,round=x['round'],metric='calls',value=x['calls'],pid=x['pid'],pgrp=x['pgrp'],cpu_before=x['cpu_before'],cpu_after=x['cpu_after'],checksum=x['checksum'],wall_ns=x['wall_ns'],cpu_ns=x['cpu_ns'],errors=x['errors'],detail='no compiled view was established in the attempted mixed guest')
 counts=list(csv.DictReader(io.StringIO(gzip.decompress((final/'guests/compiled/session-0/call-counts.csv.gz').read_bytes()).decode())))
 add('observer',final,metric='recorded_compiled_count_rows',value=len(counts))
 for metric,value in [('KVM_attempts',3),('complete_load_admissions',2),('entries_emitted',2),('task_link_refusals',2),('process_versions_installed',0),('diagnostic_native_loop_calls',32000),('new_function_prices',0),('new_agent_decisions',0),('new_credit_ns',0)]:add('scope',final,metric=metric,value=value)
 fields=['kind','attempt','function','metric','value','detail','stage','owner','applied','slots','arm','group','round','pid','pgrp','cpu_before','cpu_after','checksum','wall_ns','cpu_ns','errors','source'];s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 paragraph=('The unchanged priority min/max syscalls pass complete-load verification (24 instructions each) and entry preparation on the livepatch comparison image, but both task links refuse -EOPNOTSUPP (`execution_context`, V). No compiled process view is installed: all 32,000 diagnostic calls execute natively with correct results, and the observer records no compiled calls. Three KVM boots cover admission and the two runtime controls. Earlier host stops retain the wrong standalone scheduler recipe and a deleted shared archive; preparation now uses build_policy.c, owned retained managers and a rebuilt common observer. These are unchanged-source controls, separate from the real TTY stable-fix replay. There is no new function price, matched per-process/livepatch cost, agent decision or credit. [CSV](results.csv) cites all four raw directories.')
 out.mkdir(parents=True,exist_ok=True);(out/'analysis.md').write_text(paragraph+'\n');(out/'results.csv').write_text(s.getvalue());assert len(s.getvalue().encode())<=1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args();render(a.out)
