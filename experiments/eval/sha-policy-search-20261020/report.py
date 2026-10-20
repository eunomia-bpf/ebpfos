#!/usr/bin/env python3
"""Summarize exploratory application costs without a retention claim."""
import argparse,csv,gzip,json,statistics,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw):
 plan=json.load(gzip.open(raw/'plan.json.gz','rt'));receipts=json.load(gzip.open(raw/'orchestration.json.gz','rt'));rows=[];prices=[];boots=0;digests=0;object_groups={}
 sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verifier_diagnostics import verifier_failure,classify
 for receipt in receipts:
  level=receipt['policy'];run=raw/level;source=str(run.relative_to(ROOT))
  rows.append(dict(kind='attempt',policy=level,value=receipt['returncode'],seconds=receipt['seconds'],raw=source))
  boots+=len(list(run.glob('probe*/control.rc.gz')))
  if receipt['returncode']:
   failures=[]
   for log in sorted(run.rglob('*-verifier.log.gz')):
    message,instruction=verifier_failure(gzip.decompress(log.read_bytes()).decode(errors='replace'))
    if message and not message.startswith(('no terminating verifier diagnostic','processed ')):failures.append(dict(kind='verifier_failure',policy=level,message=message,instruction=instruction,error_class=classify(message),raw=str(log.relative_to(ROOT))))
   if failures:rows.extend(failures)
   else:
    logs=[]
    for log in sorted(run.glob('*.log.gz')):
     text=gzip.decompress(log.read_bytes()).decode(errors='replace')
     try:failed=json.loads(text.splitlines()[0]).get('rc')
     except (json.JSONDecodeError,IndexError,AttributeError):failed=False
     if failed:logs.append(dict(kind='compiler_failure',policy=level,stage=log.name.removesuffix('.log.gz'),message=text.split('\n',1)[-1].strip()[:3000],raw=str(log.relative_to(ROOT))))
    rows.extend(logs or [dict(kind='batch_failure',policy=level,message=gzip.decompress((raw/(level+'.log.gz')).read_bytes()).decode(errors='replace')[-3000:],raw=source)])
   continue
  obj=gzip.decompress((run/'proposal.o.gz').read_bytes());same=next((label for label,data in object_groups.items()if data==obj),'');object_groups[level]=obj
  rows.append(dict(kind='object_comparison',policy=level,metric='identical_candidate_to',value=same or level,scope='whole emitted object bytes; repeated recipes do not establish distinct compiler effects',raw=source))
  with gzip.open(run/'report.csv.gz','rt')as f:child=list(csv.DictReader(f))
  for item in child:
   item=dict(item,policy=level);rows.append(item)
   if item['kind']=='exploratory_price':prices.append(item)
   if item['kind']=='count'and item['metric']=='checked_digests':digests+=int(item['value'])
  p=[r for r in child if r['kind']=='exploratory_price'];rows.append(dict(kind='policy_summary',policy=level,gain_base_min=min(float(r['gain_base_percent'])for r in p),gain_base_max=max(float(r['gain_base_percent'])for r in p),gain_unchanged_min=min(float(r['gain_unchanged_percent'])for r in p),gain_unchanged_max=max(float(r['gain_unchanged_percent'])for r in p),scope='descriptive complete 1MiB OpenSSL jobs; independently loaded copies, no native baseline or selection',raw=source))
 clock=json.load(gzip.open(raw/'clock.json.gz','rt'))
 for metric,value in [('policies',len(receipts)),('successful_policies',sum(not r['returncode']for r in receipts)),('distinct_candidate_objects',len(set(object_groups.values()))),('KVM_boots',boots),('checked_digests',digests),('runner_seconds',clock['runner_seconds']),('episode_wall_seconds',clock['episode_wall_seconds']),('future_jobs',0),('new_native_boots',0)]:rows.append(dict(kind='count',metric=metric,value=value,scope=clock['scope']if metric.endswith('seconds')else 'exploratory search only'))
 if (raw/'fixture-input-readback.json.gz').exists():
  checks=json.load(gzip.open(raw/'fixture-input-readback.json.gz','rt'));rows.append(dict(kind='fixture_restore',metric='unchanged_archived_helper_binaries',value=sum(r['identical']for r in checks),scope='scalar and application evaluators restore verified WK tools instead of ephemeral RT work directories'))
 fields=list(dict.fromkeys(k for row in rows for k in row))
 with(HERE/'results.csv').open('w',newline='')as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 summaries=[r for r in rows if r['kind']=='policy_summary'];gains=[float(r['gain_base_percent'])for r in prices];controls=[float(r['gain_unchanged_percent'])for r in prices]
 ranges=f'complete-job gains span {min(gains):+.2f}–{max(gains):+.2f}% against the original and {min(controls):+.2f}–{max(controls):+.2f}% against unchanged replacement'if prices else 'no policy reached an executable probe'
 text=f'Fixed LLVM policies '+', '.join(plan['levels'])+f' preserve separate Linux SHA call boundaries and disable unrolling; {len(summaries)}/{len(receipts)} compile to {len(set(object_groups.values()))} distinct emitted object(s). {boots} KVM copies pass linked-component probes with {digests} checked OpenSSL digests and provider receipts; identical objects cannot support a causal policy ranking. Descriptive '+ranges+f'. Search orchestration takes {clock["runner_seconds"]:.1f}s; elapsed time from the observed continuation start is {clock["episode_wall_seconds"]:.1f}s, including authoring and other work before the runner. These are exploratory 1MiB jobs, with no new native comparison, charged retention decision or future benefit; the earlier 0/2 retained application result remains unchanged. The generic-extension image retains the 2,048-subprogram source cap versus upstream 256 and unchanged verifier limits. Raw `{raw.relative_to(ROOT)}/`; [CSV](results.csv).\n'
 (HERE/'analysis.md').write_text(text);(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));(raw/'report.csv.gz').write_bytes(gzip.compress((HERE/'results.csv').read_bytes()));print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);a=p.parse_args();report(a.raw.resolve())
