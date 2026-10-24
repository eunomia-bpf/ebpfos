#!/usr/bin/env python3
"""Count compiler changes in a frozen completion-selected cohort."""
import argparse,csv,gzip,io,json,re
from collections import Counter,defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def read(run):
 with gzip.open(run/'rows.jsonl.gz','rt')as f:return[json.loads(x)for x in f]
def report(run,dest=None):
 run=Path(run).absolute();dest=Path(dest or HERE);dest.mkdir(parents=True,exist_ok=True);plan=record(run/'plan.json.gz');snapshots=read(run);canonical=[x for x in snapshots if x['canonical']];matched=[x for x in canonical if x['old']is not None];gained=[x for x in matched if x['new']['compiled']and not x['old']['compiled']];lost=[x for x in matched if x['old']['compiled']and not x['new']['compiled']];rows=[]
 def add(kind,**values):rows.append(dict(kind=kind,**values))
 counts=dict(canonical_denominator=plan['canonical_functions'],prepared_units=plan['prepared_functions'],generated_support_units=plan['generated_support_functions'],completed_saved_rows=len(snapshots),completed_canonical_rows=len(canonical),completed_support_rows=len(snapshots)-len(canonical),canonical_compiled=sum(x['new']['compiled']for x in canonical),canonical_compiler_failures=sum(not x['new']['compiled']for x in canonical),matched_canonical_rows=len(matched),baseline_compiled_on_matched=sum(x['old']['compiled']for x in matched),compilation_gains=len(gained),compilation_losses=len(lost),matched_compilation_delta=len(gained)-len(lost),incomplete_snapshot_files=len(plan['incomplete_files']),new_KVM_attempts=0,new_verifier_verdicts=0,new_call_prices=0,new_agent_decisions=0,new_credit_ns=0)
 for k,v in counts.items():add('count',metric=k,value=v)
 for k in['source_key','baseline_source_key','canonical_IR_BTF_equal','baseline_compiled']:add('reference',metric=k,value=plan[k])
 for label,items in[('gained',gained),('lost',lost)]:
  for x in sorted(items,key=lambda x:x['new']['function']):add('compilation_change',status=label,function=x['new']['function'],old_compiled=int(x['old']['compiled']),new_compiled=int(x['new']['compiled']),stage=x['new']['compiler_stage'],cause=x['cause'],owner=x['owner'])
 groups=defaultdict(list)
 for x in canonical:
  if not x['new']['compiled']:groups[x['cause']].append(x)
 for rank,(cause,items)in enumerate(sorted(groups.items(),key=lambda kv:(-len(kv[1]),kv[0]))[:20],1):
  examples=';'.join(sorted(x['new']['function']for x in items)[:3]);owners=';'.join(sorted({x['owner']for x in items}));add('compiler_cluster',rank=rank,cause=cause,owner=owners,count=len(items),examples=examples)
  tags=Counter(tag for x in items for tag in set((x['old']or{}).get('idiom_candidates')or['unannotated']))
  for tag,count in sorted(tags.items(),key=lambda kv:(-kv[1],kv[0])):add('compiler_cluster_idiom',rank=rank,cause=cause,idiom=tag,count=count)
 log=gzip.decompress((run/'git-controls.log.gz').read_bytes()).decode();tests=int(re.search(r'Ran (\d+) tests',log).group(1));assert record(run/'git-controls.json.gz')['returncode']==0;add('host_control',metric='local_Git_tests_passed',value=tests)
 fields=['kind','metric','value','status','function','old_compiled','new_compiled','stage','cause','owner','rank','count','examples','idiom'];stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 paragraph=(f'A completion-selected checkpoint of compiler {plan["source_key"][:12]} contains {len(canonical):,}/20,965 canonical functions: {counts["canonical_compiled"]:,} emit BPF and {counts["canonical_compiler_failures"]:,} stop in the compiler. On the same {len(matched):,} names, {len(gained):,} gain emission and {len(lost):,} lose it against {plan["baseline_source_key"][:12]} ({len(gained)-len(lost):+,} net). Canonical IR/BTF match; this is a combined pipeline delta,not a single-pass effect. The full prepared graph also contains {plan["generated_support_functions"]:,} generated support functions,excluded from the20,965 denominator. CSV ranks the top20 compiler causes with three examples and individual M2-idiom counts;overlapping idioms do not partition causes. Completed functions are not a representative whole-image estimate. New verifier admission,closure totals,call costs and agent benefit remain unmeasured;existing evaluation results stay unchanged. {tests} local-Git host controls pass: pull/rebase precedes push,dirty foreign work survives checked fast-forward,divergent dirty work stays pending,and an old lock survives a running Git process. The full census continues independently;this readback launches no compilation or KVM.')
 for a,b in [('delta,not','delta, not'),('functions,excluded','functions, excluded'),('the20,965','the 20,965'),('top20','top 20'),(';overlapping','; overlapping'),('admission,closure','admission, closure'),('totals,call','totals, call'),(';existing','; existing'),('push,dirty','push, dirty'),('fast-forward,divergent','fast-forward, divergent'),('pending,and','pending, and'),(';this','; this')]:paragraph=paragraph.replace(a,b)
 paragraph+=f' [CSV](results.csv); raw `results/{run.name}/`; live census `{plan["run"]}`.\n';(dest/'analysis.md').write_text(paragraph);(dest/'results.csv').write_bytes(data);(run/'report.csv.gz').write_bytes(gzip.compress(data));(run/'analysis.md.gz').write_bytes(gzip.compress(paragraph.encode()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.run,a.report_dir)
