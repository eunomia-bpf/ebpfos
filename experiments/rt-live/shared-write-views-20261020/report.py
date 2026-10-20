#!/usr/bin/env python3
"""Check writable shared-state preservation and keep all paired timings."""
import argparse,csv,gzip,importlib.util,json,re,statistics
from pathlib import Path
spec=importlib.util.spec_from_file_location('nonroot',Path(__file__).resolve().parents[1]/'nonroot-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
def read(path):return gzip.decompress(path.read_bytes())
def report(raw,pids,destination):
 previous.report(raw,destination,earlier=())
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);increments=0;participants=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ['receipt-observed','priced-1','priced-2']:
  root=raw/run;expected=6 if run=='receipt-observed'else 161
  for arm in ['native','compiled']:
   credentials={r['pid']:r for r in previous.base.table(root,arm,'cli-credentials.csv')}
   data=previous.base.table(root,arm,'shared-writes.csv');assert len(data)==expected*2
   seen=set();owners={};by_window={}
   for row in data:
    credential=credentials[row['pid']];assert row['uid']==credential['uid']and row['pgrp']==credential['pgrp']
    assert row['errors']=='0'and row['observed']=='512'and row['slot']in ['0','1']
    key=(row['sequence'],row['slot']);assert key not in seen;seen.add(key)
    owners.setdefault(row['slot'],set()).add(row['uid']);by_window.setdefault(row['sequence'],[]).append(row)
   assert seen=={(str(i),str(s))for i in range(expected)for s in range(2)}
   assert len(owners['0'])==len(owners['1'])==1 and owners['0']!=owners['1']
   assert {r['pid']for r in data}==set(credentials)
   audit=previous.base.table(root,arm,'shared-audit.csv');assert len(audit)==1
   assert audit[0]==dict(windows=str(expected),participants='2',increments=str(expected*512),errors='0')
   increments+=expected*512;participants+=len(data)
   cpu_pairs={}
   trace=read(root/arm/'sqlite-errors.log.gz').decode()
   for pid,sample,cpu in re.findall(r'warm parent=(\d+) sample=([01]) cpu=(-?\d+)',trace):cpu_pairs.setdefault(pid,{})[sample]=int(cpu)
   assert len(cpu_pairs)==2 and all(set(pair)=={'0','1'}and pair['0']==pair['1']and pair['0']>=0 for pair in cpu_pairs.values())
   add(kind='warm-up affinity',run=run,arm=arm,metric='stable_CPU_samples',value=2,detail='pin before warm-up; retain the original migration rejection')
   add(kind='writable shared state',run=run,arm=arm,metric='shared_increments',value=expected*512,detail=f'{expected} two-UID windows; 256 increments per caller; each sees 512 through a second writable MAP_SHARED alias; future windows stay zero')
   if arm=='compiled':
    policies={}
    for group in range(2):
     for row in previous.base.table(root,arm,f'applications-{group}.csv'):policies[(row['pid'],int(row['sequence']))]=int(row['version'])
    for sequence,pair in by_window.items():
     if int(sequence)==0:continue
     versions={policies[(r['pgrp'],int(sequence))]for r in pair}
     add(kind='shared window policies',run=run,arm=arm,cell=sequence,metric='co_running_versions',value=';'.join(map(str,sorted(versions))),detail='same writable counter window; application row supplies the selected logical policy')
 for run in ['pipeline','closure-pipeline']:
  attempts=json.loads(read(pids/run/'source-providers/attempts.json.gz'));assert len(attempts)==2
  for attempt in attempts:
   assert attempt['stage']=='source-imports'and attempt['rc']==(1 if run=='pipeline'else 0)
   add(kind='PID source join',run=run,metric=attempt['function'],value=attempt['rc'],detail='old tool treats --source-closure as a filename'if run=='pipeline'else 'original provider joins; no native helper substitute')
 checked=json.loads(read(pids/'closure-pipeline/source-providers/verified.json.gz'));assert len(checked)==2
 for row in checked:
  assert not row['ready']and row['stage']=='assembly-requirements'and 'CALL64pcrel32'in row['diagnostic']
  add(kind='PID closure refusal',metric=row['function'],value=0,detail='joined original source still requires a linked scalar register ABI; not compiled, verified or published')
 diagnostic=raw/'unpinned-cpu';trace=read(diagnostic/'native/sqlite-errors.log.gz').decode();pairs={}
 for pid,sample,cpu in re.findall(r'warm parent=(\d+) sample=([01]) cpu=(-?\d+)',trace):pairs.setdefault(pid,{})[sample]=int(cpu)
 assert read(diagnostic/'native/launch.rc.gz').strip()==b'6'
 assert '2281611264|16384'in trace and 'line=632'in trace and 'wait parent='not in trace
 migrations=[pair for pair in pairs.values()if set(pair)=={'0','1'}and pair['0']!=pair['1']];assert migrations
 add(kind='counterexample',run='unpinned-cpu',arm='native',metric='warm_migrations',value=len(migrations),detail='both queries return the expected values and exit successfully; migration causes readiness failure')
 for run in ['initial-priced-1','captured-native-failure','trace-native-failure']:
  assert read(raw/run/'native/launch.rc.gz').strip()==b'6'
  add(kind='earlier incomplete pair',run=run,arm='native',metric='launch_rc',value=6,detail='warm-up before CPU pinning; no completed differential')
 # Keep the complete compiled timing arm from the first incomplete pair; it
 # cannot support a comparative claim without its native differential.
 data=previous.base.table(raw/'initial-priced-1','compiled','pairs.csv');assert len(data)==160
 for cell in ['native','unchanged','eager','per-process','reverse']:
  values=[int(row['makespan_ns'])for row in data if row['cell']==cell];assert len(values)==32
  add(kind='incomplete pair timing',run='initial-priced-1',arm='compiled',cell=cell,metric='median_ns',value=statistics.median(values),detail='all 32 blocks retained; native warm-up failed; no gain claim')
 for metric,value in [('checked_shared_increments',increments),('shared_alias_participants',participants)]:add(kind='summary',metric=metric,value=value)
 with destination.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
 print(dict(shared_increments=increments,participants=participants))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','pids','csv']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();report(a.raw,a.pids,a.csv)
