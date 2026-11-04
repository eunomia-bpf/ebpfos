#!/usr/bin/env python3
"""Read the full strict scheduler cut; keep boundary changes noncausal."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
import argparse,csv,gzip,io,json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from scheduler_kinds import kind
from module_readiness import table_parts

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def write(out,name,rows):
 assert rows,name
 with(out/(name+'.csv')).open('w')as f:
  q=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');q.writeheader();q.writerows(rows)
 assert(out/(name+'.csv')).stat().st_size<=1000000,name

def report(raw,out,publish_raw=True):
 out.mkdir(parents=True,exist_ok=True);arm=raw/'sched';result=read(arm/'result.json.gz');audit=read(arm/'audit.json.gz');identity=read(arm/'identity.json.gz')
 assert result['roots']==827 and audit['own_body_evidence_matches']and audit['complete_triplets']==audit['exact_receipts']==result['ready']
 expected={r['function']for r in csv.DictReader((ROOT/'experiments/wk-module-cut/large-members.csv').open())if r['module']=='kernel/sched'}
 roots={r['function']:r for r in result['root_rows']};assert roots.keys()==expected
 allrows=[json.loads(x)for x in gzip.decompress((arm/'per-function.jsonl.gz').read_bytes()).decode().splitlines()]
 assert len({r['id']for r in allrows})==len(allrows)
 diagnostics={}
 if any((arm/'kvm').glob('*.tar.gz')):
  import report as whole_report
  refreshed=deepcopy(allrows)
  whole_report.refresh_failure_diagnostics(arm,[r for r in refreshed if r.get('compilation_attempted',True)])
  diagnostics={r['function']:r for r in refreshed}
  for row in allrows:
   fresh=diagnostics[row['function']]
   assert (fresh['admitted'],fresh['own_body_verdict'])==(row['admitted'],row['own_body_verdict'])
 named=[]
 for load in allrows:
  for verdict in load.get('subprogram_verdicts',[]):
   named.append(dict(load_id=load['id'],load_root=load['function'],body=verdict.get('function')or verdict['raw_function'],subprogram=verdict['subprogram'],verdict=verdict['verdict'],instruction=verdict.get('instruction','')))
 functions=[]
 for n,r in sorted(roots.items()):
  assert bool(r['admitted'])==(r['own_body_verdict']=='admitted')
  if r['admitted']:assert any(v['body']==n and v['verdict']=='admitted'for v in named),n
  label=r.get('normalized_cause')or'';fresh=diagnostics.get(n,{})
  if label=='no_diagnostic'and fresh.get('verifier_message'):
   label=whole_report.cause(fresh)
  functions.append(dict(function=n,kind=kind(n),compiled=bool(r['compiled']),own_body_admitted=bool(r['admitted']),complete_load_admitted=r.get('rc')==0,closure_complete=bool(r['closure_complete']),own_body_verdict=r['own_body_verdict'],cause=label,own_instruction=r.get('verifier_instruction',''),load_instruction=r.get('load_verifier_instruction',''),failed_subprogram=r.get('failed_subprogram',''),blocking_callees=';'.join(r.get('blocking_callees',[])),real_entry_execution_measured=False,new_link_credit=0))
 assert sum(r['compiled']for r in functions)==result['compiled']and sum(r['own_body_admitted']for r in functions)==result['admitted']and sum(r['closure_complete']for r in functions)==result['closure_complete']
 table_parts(out,'per-function',functions)
 # Use the existing byte-bounded partitioner; retain every dependency and body.
 table_parts(out,'per-subprogram',named)
 write(out,'summary',[dict(metric=k,value=v)for k,v in dict(functions=827,compiled=result['compiled'],own_body_admitted=result['admitted'],complete_load_admitted=sum(r['complete_load_admitted']for r in functions),closure_complete=result['closure_complete'],actual_load_triplets=audit['complete_triplets'],per_subprogram_records=len(named),new_link_credit=0,real_entry_execution_measured=False).items()])
 before={r['function']:r for r in csv.DictReader((ROOT/'archive/experiments/p-asm-files/binding-frontier-20261017/functions.csv').open())}
 joined=[]
 for n,p in sorted(before.items()):
  r=roots[n];joined.append(dict(function=n,P_before_compiled=p['before_compiled'],P_after_compiled=p['after_compiled'],P_after_own_body=p['after_own_body'],WK_full_cut_compiled=bool(r['compiled']),WK_full_cut_own_body=r['own_body_verdict'],WK_full_cut_closure_complete=bool(r['closure_complete']),WK_cause=r.get('normalized_cause')or'',WK_instruction=r.get('verifier_instruction',''),comparison='Different complete cut/preparation; not an isolated rule delta'))
 assert len(joined)==113;write(out,'P-scope-join',joined)
 counts=[]
 for k in sorted({kind(n)for n in roots}):
  rows=[r for r in functions if r['kind']==k];counts.append(dict(kind=k,functions=len(rows),compiled=sum(r['compiled']for r in rows),own_body_admitted=sum(r['own_body_admitted']for r in rows),closure_complete=sum(r['closure_complete']for r in rows),new_link_credit=0))
 write(out,'kinds',counts)
 if publish_raw:
  stream=io.StringIO();q=csv.DictWriter(stream,fieldnames=list(functions[0]),lineterminator='\n');q.writeheader();q.writerows(functions);(raw/'per-function.csv.gz').write_bytes(gzip.compress(stream.getvalue().encode(),mtime=0))
 return dict(compiled=result['compiled'],own=result['admitted'],closure=result['closure_complete'],complete_loads=sum(r['complete_load_admitted']for r in functions),load_triplets=audit['complete_triplets'],body_records=len(named),image=identity['input']['image'],new_link_credit=0)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();print(json.dumps(report(a.raw,a.out)))
