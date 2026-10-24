#!/usr/bin/env python3
"""Independent raw checks for source refusal, copy results, selection and cost."""
import argparse,csv,gzip,io,json,math,random,statistics
from pathlib import Path
def obj(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def audit(path):
 rows=list(csv.DictReader(path.open()));totals=dict(KVM_boots=0,worker_read_requests=0,choice_read_requests=0,oracle_read_requests=0,worker_jobs=0,object_refusals=0,object_publications=0,choice_episodes=0,heldout_before_mismatches=0,heldout_selected_mismatches=0,heldout_comparisons=0);images={}
 for row in rows:
  p=Path(row['source']);kind=row['kind']
  if kind in ['build','preflight','runner','suite']:
   raw=obj(p);assert row['value']==str(raw['returncode'])=='0'and row['elapsed_ns']==str(raw['elapsed_ns'])
  elif kind=='upstream':
   assert row['value']==obj(p)['upstream_commit']=='ab04de8ec235ab03573e7ef33b21c357ba248b5f'
   def body(data):
    start=data.index(b'static ssize_t read_zero(');return data[start:data.index(b'\n}',start)+2]+b'\n'
   before=gzip.decompress((p.parent/'before-upstream-mem.c.gz').read_bytes());fixed=gzip.decompress((p.parent/'fixed-upstream-mem.c.gz').read_bytes());assert body(before)!=body(fixed)
   assert body(fixed)==gzip.decompress((p.parent/'fixed-source.c.gz').read_bytes())
  elif kind=='canonical_function':
   membership=obj(p);member=[x for x in membership['functions']if x['function']==row['function']];assert len(member)==1 and row['value']==member[0]['id']
   actual=[x for x in csv.DictReader(io.StringIO(gzip.decompress(Path(membership['source']).read_bytes()).decode()),delimiter='\t')if x['function']==row['function']];assert len(actual)==1 and actual[0]['id']==row['value']
  elif kind=='effects':assert row['value']==str(int(obj(p)['complete']))=='0'
  elif kind=='cause':assert row['metric']in obj(p)['unresolved']and row['value']=='1'and row['owner']=='RT'
  elif kind=='guest':
   meta=obj(p);assert '-enable-kvm'in meta['argv']and row['value']==meta['image_sha256'];totals['KVM_boots']+=1;images.setdefault(row['run'],[]).append(row['value'])
   folder=p.parent/('native-link'if row['backend']=='native'else'livepatch');assert gzip.decompress((folder/'launch.rc.gz').read_bytes()).strip()==b'0'
  elif kind=='object_refusal':
   values=[json.loads(x)for x in gzip.decompress(p.read_bytes()).splitlines()];actual=[x for x in values if x.get('name')==row['version']];assert len(actual)==1;raw=actual[0];assert row['value']==str(raw['errno'])=='-95'and row['reason']==raw['reason']=='unresolved_source_effects'and row['publications']==str(raw['kernel_publications'])=='0'and row['resident_views']==str(raw['resident_views'])=='0';totals['object_refusals']+=1;totals['object_publications']+=raw['kernel_publications']
  elif kind=='worker':
   raw=table(p);assert row['cases']==str(len(raw));assert row['pid']==raw[0]['pid']and row['pgrp']==raw[0]['pgrp']==row['pid']
   for field in ['calls','mismatches','unexpected_errors','wall_ns']:
    key='repeats'if field=='calls'else field;assert row[field]==str(sum(int(x[key])for x in raw))
   assert row['unexpected_errors']=='0'
   for x in raw:assert x['zeroed']==x['valid']and int(x['valid'])>0 and int(x['valid'])<4096 and x['cpu']in ['1','2']
   if row['phase'].startswith('before-'):assert row['mismatches']==row['calls']and all(x['returned']=='-14'for x in raw)
   else:assert row['mismatches']=='0'and all(x['returned']==x['valid']for x in raw)
   totals['worker_read_requests']+=int(row['calls'])
  elif kind=='job':
   raw=table(p);assert len(raw)==1
   for key,value in raw[0].items():assert row[key]==value
   assert row['wait_status']=='0'and int(row['cpu_ns'])>0;totals['worker_jobs']+=1
   worker=table(p.with_name(p.name.replace('-job.csv.gz','.csv.gz')));assert worker[0]['pid']==row['child_pid']
  elif kind=='switch':
   actual=table(p);actual=[x for x in actual if x['operation']==row['operation']];assert len(actual)==1
   for key,value in actual[0].items():assert row[key]==value
   assert row['result']=='0'if row['backend']=='native'else row['errno']=='0'
  elif kind=='choice_case':
   raw=[x for x in table(p)if x['phase']==row['phase']and x['case']==row['case']];assert len(raw)==1
   for key,value in raw[0].items():assert row[key]==value
   assert row['oracle_returned']==row['oracle_zeroed']==row['valid'];assert row['mismatch']==str(int(row['returned']!=row['oracle_returned']or row['zeroed']!=row['oracle_zeroed']));totals['choice_read_requests']+=1
   if row['phase']=='holdout-before':totals['heldout_before_mismatches']+=int(row['mismatch'])
   if row['phase']=='holdout-selected':totals['heldout_selected_mismatches']+=int(row['mismatch']);totals['heldout_comparisons']+=1
  elif kind=='choice':
   raw=table(p);assert len(raw)==1
   for key,value in raw[0].items():assert row[key]==value
   cases=table(p.with_name('choice-cases.csv.gz'));sets={label:{x['valid']for x in cases if x['phase']==label}for label in ['pilot-before','pilot-fixed','holdout-before','holdout-selected']};assert sets['pilot-before']==sets['pilot-fixed']and len(sets['pilot-before'])==16 and sets['holdout-before']==sets['holdout-selected']and len(sets['holdout-before'])==64 and not(sets['pilot-before']&sets['holdout-before'])
   before=sum(int(x['mismatch'])for x in cases if x['phase']=='pilot-before');fixed=sum(int(x['mismatch'])for x in cases if x['phase']=='pilot-fixed');assert row['before_errors']==str(before)=='16'and row['fixed_errors']==str(fixed)=='0'and row['winner']==str(2 if fixed<before else 1)=='2'and row['code_candidates_generated']=='0';totals['choice_episodes']+=1;totals['oracle_read_requests']+=80
  elif kind=='paired_cycle':
   field='cpu_ns'if row['metric'].startswith('child_CPU')else'wall_ns';other='linked'if row['backend']=='native'else'livepatch';phase=row['phase'];native=sum(int(table(p/(phase+'-native-'+g+'-job.csv.gz'))[0][field])for g in ['old','fixed']);changed=sum(int(table(p/(phase+'-'+other+'-'+g+'-job.csv.gz'))[0][field])for g in ['old','fixed']);assert row['original']==str(native)and row['changed']==str(changed)and math.isclose(float(row['value']),changed/native,rel_tol=1e-10)
  elif kind not in ['summary','scope']:raise AssertionError('unexpected row kind '+kind)
 for ids in images.values():assert len(ids)==2 and len(set(ids))==1
 for row in [x for x in rows if x['kind']=='summary']:
  assert row['repeats']==str(obj(Path(row['source']).parent/'protocol.json.gz')['repeats'])
  metric=row['metric'].removesuffix('_median').removesuffix('_low').removesuffix('_high');values=[float(x['value'])for x in rows if x['kind']=='paired_cycle'and x['run']==row['run']and x['backend']==row['backend']and x['metric']==metric];assert len(values)==8;rng=random.Random(0x574b5a45524f);samples=[]
  for _ in range(20000):
   draw=sorted(values[int(rng.random()*8)]for _ in range(8));samples.append((draw[3]+draw[4])/2)
  samples.sort();wanted=statistics.median(values)if row['metric'].endswith('_median')else samples[499 if row['metric'].endswith('_low')else 19499];assert math.isclose(float(row['value']),wanted,rel_tol=1e-10)
 for metric,value in totals.items():assert [x['value']for x in rows if x['kind']=='scope'and x['metric']==metric]==[str(value)]
 for metric,value in [('supplied_source_versions',2),('unique_choice_problems',1),('unique_holdout_offsets',64),('patches_synthesized',0),('process_scoped_versions_installed',0),('new_function_prices',0),('new_credit_ns',0)]:assert [x['value']for x in rows if x['kind']=='scope'and x['metric']==metric]==[str(value)]
 assert path.stat().st_size<=1_000_000;print(totals)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();audit(a.report)
