#!/usr/bin/env python3
"""Check the frozen compiler cohort, matching and cause counts from saved rows."""
import argparse,csv,gzip,io,json,re,sys
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def audit(run,report=None):
 run=Path(run).absolute();plan=record(run/'plan.json.gz');rows=list(csv.DictReader(io.StringIO(Path(report).read_text()if report else gzip.decompress((run/'report.csv.gz').read_bytes()).decode())))
 with gzip.open(run/'rows.jsonl.gz','rt')as f:saved=[json.loads(x)for x in f]
 source=Path(plan['run']);reference=Path(plan['baseline']);original={}
 with gzip.open(reference/'per-function.jsonl.gz','rt')as f:
  for line in f:
   x=json.loads(line);original[x['function']]=x
 canonical={line.split('\t')[0]for line in gzip.decompress((source/'source-names.gz').read_bytes()).decode().splitlines()if line and not line.startswith('{')};inventory=list(csv.DictReader(gzip.open(source/'functions.tsv.gz','rt'),delimiter='\t'));assert len(canonical)==20965
 code=gzip.decompress((run/'classifier.py.gz').read_bytes());sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));ns={'__file__':str(ROOT/'experiments/wk-whole-kernel/report.py'),'__name__':'wk_checkpoint_audit_classifier'};exec(compile(code,ns['__file__'],'exec'),ns)
 cohorts=[];groups=defaultdict(list);seen=set();compiled=old_compiled=gained=lost=helper=0
 for x in saved:
  new=x['new'];name=new['function'];assert name not in seen;seen.add(name);assert x['canonical']==(name in canonical)
  producer=record(source/'rows'/(str(new['id'])+'.json.gz'))
  for k in['function','compiled','compiler_stage','compiler_message','instructions','input_ir_hash']:assert producer.get(k)==new.get(k)
  old=original.get(name)
  if old is None:assert x['old']is None
  else:assert x['old']=={k:old.get(k)for k in['function','compiled','compiler_stage','compiler_message','instructions','idiom_candidates']}
  tags=(old or{}).get('idiom_candidates')or[]
  if not new['compiled']:
   label=ns['normalize_cause_label'](ns['compiler_cause'](new,new.get('compiler_message',''))[0]);assert x['cause']==label and x['owner']==ns['owner'](label,tags)
  if name not in canonical:helper+=1;continue
  cohorts.append(x);compiled+=bool(new['compiled'])
  if not new['compiled']:groups[x['cause']].append(x)
  if old is not None:
   old_compiled+=bool(old['compiled']);gained+=bool(new['compiled'])and not old['compiled'];lost+=bool(old['compiled'])and not new['compiled']
 expected=dict(canonical_denominator=20965,prepared_units=len(inventory),generated_support_units=len({x['function']for x in inventory}-canonical),completed_saved_rows=len(saved),completed_canonical_rows=len(cohorts),completed_support_rows=helper,canonical_compiled=compiled,canonical_compiler_failures=len(cohorts)-compiled,matched_canonical_rows=sum(x['old']is not None for x in cohorts),baseline_compiled_on_matched=old_compiled,compilation_gains=gained,compilation_losses=lost,matched_compilation_delta=gained-lost,incomplete_snapshot_files=len(plan['incomplete_files']),new_KVM_attempts=0,new_verifier_verdicts=0,new_call_prices=0,new_agent_decisions=0,new_credit_ns=0)
 assert {x['metric']:int(x['value'])for x in rows if x['kind']=='count'}==expected
 changed={(x['function'],x['status'],int(x['old_compiled']),int(x['new_compiled']))for x in rows if x['kind']=='compilation_change'};assert changed=={(x['new']['function'],'gained'if x['new']['compiled']else'lost',int(x['old']['compiled']),int(x['new']['compiled']))for x in cohorts if x['old']is not None and x['old']['compiled']!=x['new']['compiled']}
 ordered=sorted(groups.items(),key=lambda item:(-len(item[1]),item[0]))[:20];clusters=[x for x in rows if x['kind']=='compiler_cluster'];assert len(clusters)==len(ordered)
 for rank,((label,items),row)in enumerate(zip(ordered,clusters),1):
  assert int(row['rank'])==rank and row['cause']==label and int(row['count'])==len(items);assert row['examples']==';'.join(sorted(x['new']['function']for x in items)[:3]);assert row['owner']==';'.join(sorted({x['owner']for x in items}))
  tags=Counter(tag for x in items for tag in set((x['old']or{}).get('idiom_candidates')or['unannotated']));actual={x['idiom']:int(x['count'])for x in rows if x['kind']=='compiler_cluster_idiom'and int(x['rank'])==rank};assert actual==dict(tags)
 assert plan['canonical_IR_BTF_equal']==all(record(source/'identity.json.gz')['input'][k]==record(reference/'identity.json.gz')['input'][k]for k in['linked-ir.bc','vmlinux.btf'])
 reference_rows={x['metric']:x['value']for x in rows if x['kind']=='reference'};assert reference_rows=={k:str(plan[k])for k in['source_key','baseline_source_key','canonical_IR_BTF_equal','baseline_compiled']}
 log=gzip.decompress((run/'git-controls.log.gz').read_bytes()).decode();tests=int(re.search(r'Ran (\d+) tests',log).group(1));assert record(run/'git-controls.json.gz')['returncode']==0 and 'OK'in log;assert [x['value']for x in rows if x['kind']=='host_control']==[str(tests)]
 proof=dict(checked_completed_rows=len(saved),checked_canonical_rows=len(cohorts),matched_canonical_rows=expected['matched_canonical_rows'],canonical_compiled=compiled,compilation_gains=gained,compilation_losses=lost,compiler_clusters=len(clusters),canonical_IR_BTF_equal=plan['canonical_IR_BTF_equal'],host_Git_controls_passed=tests,new_KVM_attempts=0,new_verifier_verdicts=0,new_call_prices=0,new_agent_decisions=0,new_credit_ns=0)
 (run/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.run,a.report)
