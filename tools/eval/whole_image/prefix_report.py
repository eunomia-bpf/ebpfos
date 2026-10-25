"""Derive cause-first clusters and matched closure movement from frozen snapshots."""
from pathlib import Path
from collections import Counter
import gzip,json,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(Path(__file__).parent))
from runtime.measure.measurement import table,table_rows
from checkpoint_delta import compare,first_stop
from object_closure import prior_proofs
from report import owner

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/prefix-refresh-current.json').read_text());raw=Path(state['raw']);out=Path(state['out'])
 data=json.loads(gzip.decompress((raw/'comparison-inputs.json.gz').read_bytes()))
 joined,counts,advances=compare(data['before'],data['after'],set(data['busybox']),set(data['scheduler']))
 for name,rows in [('comparison-functions',joined),('comparison-counts',counts),('admitted-past-class',advances)]:table(out,name,rows)
 snapshot=raw/'older-closure-snapshot.json.gz'
 if snapshot.exists():old=set(json.loads(gzip.decompress(snapshot.read_bytes())))
 else:
  proofs=prior_proofs([ROOT/'results/wk-open-image-20261018T032107Z'])
  old={r['function']for r in data['before']if(r['function'],r.get('verdict_cache_key'))in proofs}
  snapshot.write_bytes(gzip.compress(json.dumps(sorted(old)).encode(),mtime=0))
 prefix={r['function']for r in data['after']};current={r['function']for r in json.loads(gzip.decompress((raw/'records.json.gz').read_bytes()))if r['emitted_closure_complete']}
 table(out,'closure-comparison',[dict(function=name,before_emitted_closure=int(name in old),after_emitted_closure=int(name in current),change='gained'if name not in old else'retained'if name in current else'not established',scope='matched original in current prefix; actual object/recipe capsules,not source equivalence')for name in sorted((old&prefix)|current)])
 table(out,'closure-delta',[dict(matched_prefix_functions=len(prefix),before_emitted_closures=len(old&prefix),after_emitted_closures=len(current),gained=len(current-old),lost=len((old&prefix)-current),older_positive_suffix_pending=len(old-prefix),new_compiler_calls=0,new_KVM_calls=0,new_links=0)])
 causes=Counter();assembly=Counter()
 for row in data['after']:
  cause=first_stop(row,'complete')
  if not cause:continue
  if cause.startswith(('assembly:','assembly_abi:','assembly_decode:')):assembly[cause]+=1;cause='assembly: inline asm'
  causes[cause]+=1
 zero=['assembly: inline asm','codegen: unimplemented opcode','dependency not compiled']
 table(out,'complete-first-causes',[dict(cause=c,functions=causes[c],owner=owner(c,[]))for c in sorted(set(causes)|set(zero),key=lambda c:(-causes[c],c))])
 if assembly:table(out,'inline-asm-breakdown',[dict(cause=c,functions=n)for c,n in assembly.most_common()])
 table(out,'own-positive-helper-refused',[dict(function=r['function'],own_body_verdict=r['own_body_verdict'],load_cause=r.get('load_verifier_class'),load_instruction=r.get('load_verifier_instruction'),failed_subprogram=r.get('failed_subprogram'),load_message=r.get('load_verifier_message'))for r in data['after']if r.get('own_body_verdict')=='admitted'and r.get('rc')!=0])
 first=lambda stem:next(p.name for p in sorted(out.glob(stem+'*.csv')))
 p=out/'analysis.md';body=p.read_text().replace('[all inspected roots](functions.csv)','[all inspected roots]('+first('functions')+')')
 if '\n## Matched closure and cause detail'in body:body=body.split('\n## Matched closure and cause detail')[0]
 body+='\n## Matched closure and cause detail\n\nThe same-name prefix retains'+str(len(old&prefix))+' earlier emitted closures andestablishes'+str(len(current))+' now:+'+str(len(current-old))+'/-'+str(len((old&prefix)-current))+'. Five earlier positive suffix names remain pending inthis frozen prefix. [Exact membership](closure-comparison.csv),[counts](closure-delta.csv). Closure credit isindependent ofthe current native-entry-context withdrawal. [Ranked complete-object first causes](complete-first-causes.csv) aggregate inline assembly only as its own cause,withthe detailed mechanisms in[the breakdown](inline-asm-breakdown.csv);opcode anddependency rows remain visible even atzero. [Own-positive/helper-refused roots]('+first('own-positive-helper-refused')+') keep the two verdict scopes separate.\n'
 p.write_text(body)
 for name in ['prefix_report.py','checkpoint_delta.py','report.py','retention.py','native_dependencies.py']:
  (raw/(name+'.gz')).write_bytes(gzip.compress((Path(__file__).parent/name).read_bytes(),mtime=0))
 print(json.dumps(dict(closure_before=len(old&prefix),closure_after=len(current),closure_gains=len(current-old),closure_losses=len((old&prefix)-current),first_causes=causes.most_common(8))),flush=True)

if __name__=='__main__':main()
