#!/usr/bin/env python3
"""Keep object refusals, global cost and bounded supplied-version choices separate."""
import argparse,csv,gzip,io,json,random,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def obj(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def render(builds,preflights,runs,out):
 rows=[];totals=dict(KVM_boots=0,worker_read_requests=0,choice_read_requests=0,oracle_read_requests=0,worker_jobs=0,object_refusals=0,object_publications=0,choice_episodes=0,heldout_before_mismatches=0,heldout_selected_mismatches=0,heldout_comparisons=0);ratios={};images={};repetitions={}
 def add(kind,source,**x):rows.append(dict(kind=kind,source=str(source),**x))
 for raw in sorted({p.parent for p in runs if(p.parent/'suite-exit.json.gz').exists()}):
  data=obj(raw/'suite-exit.json.gz');add('suite',raw/'suite-exit.json.gz',metric='returncode',value=data['returncode'],elapsed_ns=data['elapsed_ns'])
 for number,raw in enumerate(builds,1):
  data=obj(raw/'build-exit.json.gz');add('build',raw/'build-exit.json.gz',run=number,metric='returncode',value=data['returncode'],elapsed_ns=data['elapsed_ns']);protocol=obj(raw/'protocol.json.gz');add('upstream',raw/'protocol.json.gz',run=number,metric='upstream_commit',value=protocol['upstream_commit']);assert protocol['fixed_body_identical_to_current']
 for number,raw in enumerate(preflights,1):
  data=obj(raw/'runner-exit.json.gz');add('preflight',raw/'runner-exit.json.gz',run=number,metric='returncode',value=data['returncode'],elapsed_ns=data['elapsed_ns'])
  membership=raw/'canonical-source-membership.json.gz'
  if membership.exists():
   for member in obj(membership)['functions']:add('canonical_function',membership,function=member['function'],metric='source_id',value=member['id'])
  for version in ['before','fixed']:
   data=obj(raw/(version+'-effects.json.gz'));add('effects',raw/(version+'-effects.json.gz'),version=version,metric='complete',value=int(data['complete']),owner='RT')
   for reason in data['unresolved']:add('cause',raw/(version+'-effects.json.gz'),version=version,metric=reason,value=1,owner='RT')
 for number,raw in enumerate(runs,1):
  protocol=obj(raw/'protocol.json.gz');data=obj(raw/'runner-exit.json.gz');add('runner',raw/'runner-exit.json.gz',run=number,metric='returncode',value=data['returncode'],elapsed_ns=data['elapsed_ns']);images[number]=[];repetitions[number]=protocol['repeats']
  for backend,folder in [('native',raw/'native-link'),('livepatch',raw/'livepatch')]:
   label=folder.name;meta=raw/(label+'-command.json.gz')
   if not meta.exists():continue
   data=obj(meta);assert '-enable-kvm'in data['argv'];images[number].append(data['image_sha256']);totals['KVM_boots']+=1;add('guest',meta,backend=backend,run=number,metric='image_sha256',value=data['image_sha256'])
   for path in sorted(folder.glob('*.csv.gz')):
    data=table(path);phase=path.name.removesuffix('.csv.gz')
    if not data:continue
    if 'valid'in data[0]and'group'in data[0]:
     add('worker',path,backend=backend,run=number,phase=phase,pid=data[0]['pid'],pgrp=data[0]['pgrp'],cases=len(data),calls=sum(int(x['repeats'])for x in data),mismatches=sum(int(x['mismatches'])for x in data),unexpected_errors=sum(int(x['unexpected_errors'])for x in data),wall_ns=sum(int(x['wall_ns'])for x in data));totals['worker_read_requests']+=sum(int(x['repeats'])for x in data)
    elif'child_pid'in data[0]:add('job',path,backend=backend,run=number,phase=phase,**data[0]);totals['worker_jobs']+=1
    elif path.name=='native-switches.csv.gz':
     for x in data:add('switch',path,backend=backend,run=number,phase=x['operation'],**x)
    elif 'operation'in data[0]:
     for x in data:add('switch',path,backend=backend,run=number,phase=phase,**x)
    elif path.name=='choice.csv.gz':
     for x in data:add('choice',path,backend=backend,run=number,**x);totals['choice_episodes']+=1
     totals['oracle_read_requests']+=protocol['oracle_calls']
    elif path.name=='choice-cases.csv.gz':
     for x in data:
      add('choice_case',path,backend=backend,run=number,**x);totals['choice_read_requests']+=1
      if x['phase']=='holdout-before':totals['heldout_before_mismatches']+=int(x['mismatch'])
      if x['phase']=='holdout-selected':totals['heldout_selected_mismatches']+=int(x['mismatch']);totals['heldout_comparisons']+=1
   if protocol['cycles']==8:
    other='linked'if backend=='native'else'livepatch'
    for metric,field in [('child_CPU','cpu_ns'),('sum_worker_elapsed','wall_ns')]:
     values=[]
     for cycle in range(8):
      phase=f'c{cycle:02d}';original=sum(int(table(folder/(phase+'-native-'+g+'-job.csv.gz'))[0][field])for g in ['old','fixed']);changed=sum(int(table(folder/(phase+'-'+other+'-'+g+'-job.csv.gz'))[0][field])for g in ['old','fixed']);value=changed/original;values.append(value);add('paired_cycle',folder,backend=backend,run=number,phase=phase,metric=metric+'_ratio',value=value,original=original,changed=changed)
     rng=random.Random(0x574b5a45524f);samples=sorted(statistics.median(rng.choices(values,k=8))for _ in range(20000));result=dict(median=statistics.median(values),low=samples[499],high=samples[19499]);ratios[backend,number,metric]=result
     for name,value in result.items():add('summary',folder,backend=backend,run=number,metric=metric+'_ratio_'+name,value=value,repeats=protocol['repeats'])
  assert len(set(images[number]))==1
  path=raw/'native-link/object-session.jsonl.gz'
  if path.exists():
   for line in gzip.decompress(path.read_bytes()).splitlines():
    x=json.loads(line)
    if x['op']=='prepare':add('object_refusal',path,run=number,version=x['name'],metric='errno',value=x['errno'],reason=x['reason'],publications=x['kernel_publications'],resident_views=x['resident_views'],owner='RT');totals['object_refusals']+=1;totals['object_publications']+=x['kernel_publications']
 for metric,value in totals.items():add('scope',runs[-1],metric=metric,value=value)
 for metric,value in [('supplied_source_versions',2),('unique_choice_problems',1),('unique_holdout_offsets',64),('patches_synthesized',0),('process_scoped_versions_installed',0),('new_function_prices',0),('new_credit_ns',0)]:add('scope',runs[-1],metric=metric,value=value)
 keys=['kind','backend','run','phase','version','metric','value','source'];fields=keys+sorted(set().union(*(x.keys()for x in rows))-set(keys));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);assert len(s.getvalue().encode())<=1_000_000
 before=[x for x in rows if x['kind']=='worker'and x['phase'].startswith('before-')];bad=sum(int(x['mismatches'])for x in before);calls=sum(int(x['calls'])for x in before)
 largest=max(repetitions.values());cost='';native=[x['median']for (backend,number,metric),x in ratios.items()if backend=='native'and metric=='child_CPU'and repetitions[number]==largest];klp=[x['median']for (backend,number,metric),x in ratios.items()if backend=='livepatch'and metric=='child_CPU'and repetitions[number]==largest]
 if native and klp:
  overlap=all(x['low']<=1<=x['high']for (backend,number,metric),x in ratios.items()if metric=='child_CPU'and repetitions[number]==largest)
  uncertainty='every eight-cycle guest interval includes 1, leaving cost unresolved'if overlap else'eight-cycle guest intervals remain separate in CSV'
  cost=f" At {largest:,} reads/case, whole-worker CPU medians span {min(native):.4f}–{max(native):.4f}× native for native binding and {min(klp):.4f}–{max(klp):.4f}× for livepatch; {uncertainty}."
 native_switch=[int(x['wall_ns'])for x in rows if x['kind']=='switch'and x['backend']=='native'and x['operation']not in ['prepare','close']and x['from']!=x['to']]
 klp_switch=[int(x['completion_ns'])for x in rows if x['kind']=='switch'and x['backend']=='livepatch'and x['operation']=='install']
 switches=f" Prepared native publication takes {min(native_switch)/1e6:.1f}–{max(native_switch)/1e6:.1f} ms, permitting old frames; livepatch module load through consistency takes {min(klp_switch)/1e6:.1f}–{max(klp_switch)/1e6:.1f} ms."
 paragraph=f"[Upstream ab04de8ec235](https://github.com/torvalds/linux/commit/ab04de8ec235ab03573e7ef33b21c357ba248b5f) fixes partial `/dev/zero` read counts; its fixed C body matches this image byte-for-byte. Source comparison cannot resolve user-copy assembly/register effects: checked object preparation refuses {totals['object_refusals']} proposals before publication (RT). The separate global replay reproduces {bad:,}/{calls:,} incorrect before-version returns. Bounded selection between two supplied versions repairs {totals['heldout_before_mismatches']}/{totals['heldout_comparisons']} held-out comparisons across {totals['choice_episodes']} episodes, with {totals['heldout_selected_mismatches']} selected mismatches; the same 64-offset holdout repeats, with no synthesized patch.{cost}{switches} The CSV retains {totals['KVM_boots']} KVM boots, {totals['worker_read_requests']:,} worker reads, {totals['choice_read_requests']} choice checks, {totals['oracle_read_requests']} oracle reads and build/preparation/selection clocks; no time-profit claim. Native versions are trusted built-in C. Both replacements are global; per-process fix execution, patch-generating agent benefit and individual function price remain unmeasured. Rerun: `python3 experiments/eval/native-zero-process-20261024/suite.py --work /var/tmp/wk-zero-new --out results/wk-zero-new --priced-repeats {largest}`. [CSV](results.csv)."
 out.mkdir(parents=True,exist_ok=True);(out/'analysis.md').write_text(paragraph+'\n');(out/'results.csv').write_text(s.getvalue())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build',type=Path,action='append',required=True);p.add_argument('--preflight',type=Path,action='append',required=True);p.add_argument('--run',type=Path,action='append',required=True);p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args();render(a.build,a.preflight,a.run,a.out)
