#!/usr/bin/env python3
"""Read the paired KVM records; preserve independent globals and load stops."""
from pathlib import Path
from collections import Counter
import csv,gzip,hashlib,json,sys,tarfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from report import cause,owner
from run import apply_verdict
from verifier_diagnostics import classify
from hint_triage import decision

def label(row):return 'admitted'if row['own_body_verdict']=='admitted'else cause(row)
def lane(row):
 return ''if row['own_body_verdict']=='admitted'else decision(row.get('verifier_message')or row.get('load_verifier_message',''),row.get('verifier_class')or row.get('load_verifier_class',''))['lane']

def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/caller-input-current.json').read_text());raw=Path(s['raw'])
 rows=[json.loads(l)for l in gzip.open(raw/'per-function.jsonl.gz','rt')]
 saved={}
 for p in sorted((raw/'kvm').glob('*.tar.gz')):
  with tarfile.open(p)as t:
   for m in t:
    if m.isfile():saved[Path(m.name).name]=t.extractfile(m).read()
 for row in rows:
  n=str(row['id']);actual=dict(id=row['id'],function=row['function'],compiled=True)
  apply_verdict(actual,json.loads(saved[n+'.json']),saved[n+'.verifier'].decode(errors='replace'),saved[n+'.libbpf'].decode(errors='replace'))
  for k in ['rc','own_body_verdict','verifier_message','verifier_instruction','load_verifier_message','load_verifier_instruction']:
   assert actual[k]==row[k],(n,k)
 functions=[];subs=[];offers=[];groups={arm:[]for arm in ('before','after')}
 for r in rows:
  groups[r['arm']].append(r)
  functions.append(dict(function=r['function'],source_id=r['source_id'],load_id=r['id'],arm=r['arm'],own_body_verdict=r['own_body_verdict'],complete_load_admitted=r['rc']==0,rc=r['rc'],own_stop=r.get('verifier_message',''),own_instruction=r.get('verifier_instruction'),load_stop=r.get('load_verifier_message',''),load_instruction=r.get('load_verifier_instruction'),cause=label(r),owner=lane(r)))
  for sub in r['subprogram_verdicts']:
   subs.append(dict(load_id=r['id'],arm=r['arm'],root=r['function'],function=sub['function'],subprogram=sub['subprogram'],verdict=sub['verdict'],instruction=sub.get('instruction'),message=sub.get('message','')))
  if r['arm']=='after'and r['rc']==0 and r['own_body_verdict']=='admitted':
   n=r['source_id'];source=next(x for x in csv.DictReader((HERE/'host-controls.csv').open())if int(x['id'])==n)
   offers.append(dict(id=n,function=r['function'],complete_load_admitted=1,unit=str((raw/'derived'/f'{n}-source.bc.gz').relative_to(ROOT)),object=str((raw/'load-objects'/f'{r["id"]}.o.gz').relative_to(ROOT)),load_object=str((raw/'load-objects'/f'{r["id"]}.o.gz').relative_to(ROOT)),fields=str((raw/'link'/str(r['id'])/'field-authority.tsv.gz').relative_to(ROOT))))
 table('functions',functions);table('per-subprogram',subs);table('rt-admitted',offers)
 pairs=[]
 for b in groups['before']:
  a=next(r for r in groups['after']if r['source_id']==b['source_id'])
  pairs.append(dict(function=b['function'],before=b['own_body_verdict'],after=a['own_body_verdict'],before_cause=label(b),after_cause=label(a),before_own_instruction=b.get('verifier_instruction'),after_own_instruction=a.get('verifier_instruction'),before_load_instruction=b.get('load_verifier_instruction'),after_load_instruction=a.get('load_verifier_instruction'),before_stop=b.get('load_verifier_message',''),after_stop=a.get('verifier_message')or a.get('load_verifier_message','')))
 table('changed-bodies',pairs)
 busybox={r['function']for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')}
 bb=[r for r in pairs if r['function']in busybox]
 table('busybox-first-stops',bb)
 summary=[]
 for arm,selected in groups.items():
  summary.append(dict(arm=arm,compiled=len(selected),own_admitted=sum(r['own_body_verdict']=='admitted'for r in selected),own_rejected=sum(r['own_body_verdict']=='rejected'for r in selected),not_checked=sum(r['own_body_verdict']=='not_checked'for r in selected),complete_load_admitted=sum(r['rc']==0 for r in selected),closure_complete='unmeasured; checked native boundary',linked_in_place=0,new_original_body_compiles=0))
 table('counts',summary)
 ranked=Counter(cause(r)for r in groups['after']if r['own_body_verdict']!='admitted')
 classes=[dict(cause=c,owner='/'.join(sorted({lane(r)for r in groups['after']if r['own_body_verdict']!='admitted'and cause(r)==c})),functions=n)for c,n in ranked.most_common()]
 for c,o in [('inline_assembly','P'),('unimplemented_opcode','U'),('dependency_not_compiled','P/U/V/SC')]:classes.append(dict(cause=c,owner=o,functions=0))
 table('classes',classes)
 (HERE/'blocking-callees.csv').write_text('callee,functions,owner\n')
 contracts={r['function']:r for r in csv.DictReader((HERE/'contract-readback.csv').open())}
 assert all(contracts[r['function']]['frozen_before_tags_match_source']=='True'for r in groups['after']if r['own_body_verdict']=='admitted')
 metrics=json.loads(gzip.decompress((raw/'cache-metrics.json.gz').read_bytes()))['operations']
 table('readback',[dict(check=k,value=v)for k,v in dict(initial_KVM_boots=len(list((raw/'attempt-0/kvm').glob('*.serial.gz'))),final_new_KVM_boots=len(list((raw/'kvm').glob('*.serial.gz'))),final_verdicts_reused=metrics['stock_load_reused'],final_changed_objects_loaded=metrics['stock_load_executed'],complete_final_triplets=len(rows),independent_raw_verdict_readbacks=len(rows),changed_source_definitions=0,source_lowering_recompiles=0,initial_diagnostic_codegen_objects=212,whole_image_epochs_started=0,actual_code_executions=0).items()])
 after=summary[1]
 print(json.dumps(dict(summary=summary,classes=classes,offers=len(offers))),flush=True)

if __name__=='__main__':main()
