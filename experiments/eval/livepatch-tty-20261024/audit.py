#!/usr/bin/env python3
"""Independent raw readback of the livepatch scope, timings and paired costs."""
from pathlib import Path
import argparse
import csv
import gzip
import io
import json
import math
import random
import statistics

ROOT=Path(__file__).resolve().parents[3]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def audit(report):
 rows=list(csv.DictReader(report.open()));base=ROOT/'results/wk-livepatch-tty-build-20261024-01';runs=[ROOT/f'results/wk-livepatch-tty-20261024-0{i}'for i in range(1,4)]
 assert record(base/'build-exit.json.gz')['returncode']==0
 assert record(base/'module-build.json.gz')['returncode']!=0 and record(base/'module-retry/module-build.json.gz')['returncode']==0
 fixed=gzip.decompress((base/'module-retry/fixed-source.c.gz').read_bytes());before=gzip.decompress((base/'module-retry/before-source.c.gz').read_bytes());clear=b'\ttermios->c_cflag &= ~(CBAUD << IBSHIFT);\n';assert fixed.count(clear)==1 and fixed.replace(clear,b'',1)==before
 assert fixed==gzip.decompress((ROOT/'results/wk-stable-tty-intake-20261024-03/fixed.c.gz').read_bytes())
 config=gzip.decompress((base/'after.config.gz').read_bytes());assert all(b'CONFIG_'+x+b'=y\n'in config for x in [b'MODULES',b'LIVEPATCH',b'UNWINDER_ORC'])
 images=[];total_pairs=0;total_cases=0;total_jobs=0;total_switches=0
 for number,run in enumerate(runs,1):
  assert record(run/'runner-exit.json.gz')['returncode']==[1,0,0][number-1]
  meta=record(run/'livepatch-command.json.gz');assert '-enable-kvm'in meta['argv'];images.append(meta['image_sha256'])
  assert b'RT_COMPONENT_COMPLETE'in gzip.decompress((run/'livepatch-serial.log.gz').read_bytes())
  assert gzip.decompress((run/'livepatch/launch.rc.gz').read_bytes()).strip()==[b'1',b'0',b'0'][number-1]
  for path in(run/'livepatch').glob('*.csv.gz'):
   actual=table(path)
   if not actual:continue
   phase=path.name.removesuffix('.csv.gz')
   if'mismatches'in actual[0]:
    saved=[x for x in rows if x['kind']=='case'and x['run']==str(number)and x['phase']==phase];assert len(actual)==len(saved)==9
    for raw,row in zip(actual,saved):
     for field in ['repeats','pid','pgrp','requested_output','input_flag','observed_input','syscall_errors','wall_ns','cpu_ns']:assert row[field]==raw[field]
     assert row['value']==raw['mismatches']and raw['syscall_errors']=='0'and raw['pid']==raw['pgrp']
     total_pairs+=int(raw['repeats']);total_cases+=1
     if not phase.startswith('before'):assert raw['mismatches']=='0'
    peer=phase.rsplit('-',1)[0]+'-'+('fixed'if phase.endswith('-old')else'old')
    peer_table=table(run/'livepatch'/(peer+'.csv.gz'));assert actual[0]['pgrp']!=peer_table[0]['pgrp']
   elif'child_pid'in actual[0]:
    row=next(x for x in rows if x['kind']=='job'and x['run']==str(number)and x['phase']==phase);raw=actual[0]
    assert row['value']==raw['wait_status']=='0'and row['pid']==raw['child_pid']and row['cpu_ns']==raw['cpu_ns']and row['wall_ns']==raw['wall_ns']
    assert table(run/'livepatch'/(phase.removesuffix('-job')+'.csv.gz'))[0]['pid']==raw['child_pid'];total_jobs+=1
   elif'operation'in actual[0]:
    row=next(x for x in rows if x['kind']=='switch'and x['run']==str(number)and x['phase']==phase);raw=actual[0]
    assert row['value']==raw['errno']=='0'and row['wall_ns']==raw['syscall_ns'];total_switches+=1
    for field in ['completion_ns','post_syscall_ns','enabled','transition','transition_reads']:assert row[field]==raw.get(field,'')
    if number>1 and raw['operation']!='unload':assert raw['completion']in ['enabled','retired']
 assert len(set(images))==1 and total_pairs==56502 and total_cases==774 and total_jobs==72 and total_switches==34
 final=runs[-1];values={name:[]for name in ['child_CPU','sum_worker_elapsed']}
 for cycle in range(8):
  for name,field in [('child_CPU','cpu_ns'),('sum_worker_elapsed','wall_ns')]:
   native=sum(int(table(final/'livepatch'/f'c{cycle:02d}-native-{g}-job.csv.gz')[0][field])for g in ['old','fixed'])
   patched=sum(int(table(final/'livepatch'/f'c{cycle:02d}-livepatch-{g}-job.csv.gz')[0][field])for g in ['old','fixed']);ratio=patched/native;values[name].append(ratio)
   row=next(x for x in rows if x['kind']=='paired_cycle'and x['phase']==str(cycle)and x['metric']==name+'_ratio');assert math.isclose(float(row['value']),ratio,rel_tol=1e-10)
 for name,data in values.items():
  median=statistics.median(data);summary={x['metric']:float(x['value'])for x in rows if x['kind']=='summary'}
  assert math.isclose(summary[name+'_ratio_median'],median,rel_tol=1e-10)
  rng=random.Random(0x574B4B4C50);samples=[]
  for _ in range(20000):
   draw=sorted(data[int(rng.random()*8)]for _ in range(8));samples.append((draw[3]+draw[4])/2)
  samples.sort();assert math.isclose(summary[name+'_ratio_bootstrap_95_low'],samples[499],rel_tol=1e-10)and math.isclose(summary[name+'_ratio_bootstrap_95_high'],samples[19499],rel_tol=1e-10)
 for metric,value in [('KVM_attempts',3),('paired_cycles',8),('per_process_TTY_versions_installed',0),('new_function_prices',0),('new_agent_decisions',0),('new_credit_ns',0)]:assert next(x for x in rows if x['kind']=='scope'and x['metric']==metric)['value']==str(value)
 assert report.stat().st_size<=1_000_000
 print(dict(KVM_attempts=3,ioctl_pairs=total_pairs,cases=total_cases,jobs=total_jobs,switch_calls=total_switches,paired_cycles=8,per_process_links=0))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();audit(a.report)
