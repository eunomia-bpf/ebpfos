#!/usr/bin/env python3
"""Replay saved per-subprogram verdicts and exact per-root write-table deltas."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,sys,zipfile
from collections import Counter
HERE=Path(__file__).resolve().parent

def sha(data):return hashlib.sha256(data).hexdigest()
def unpack(p):return json.loads(gzip.decompress(p.read_bytes()))
def artifact(raw,name):
 p=raw/name
 if p.exists():return p.read_bytes()
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:return z.read('artifacts/'+name)
def fields(data):return {tuple(r[k]for k in ['function','btf_id','offset','size'])for r in csv.DictReader(data.decode().splitlines(),delimiter='\t')}
def write(out,name,rows):
 with(out/(name+'.csv')).open('w')as f:
  keys=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,keys,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(out/(name+'.csv')).stat().st_size<=1000000

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--runner',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);p.add_argument('--metadata',type=Path,default=HERE/'host-controls.csv');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 sys.path.insert(0,str(a.runner));import run as runner
 from retention import load_records
 from report import cause,owner
 meta=list(csv.DictReader(a.metadata.open()));saved={r['id']:r for r in map(json.loads,gzip.open(a.raw/'per-function.jsonl.gz','rt'))};receipts={}
 for path in sorted((a.raw/'kvm').glob('*.tar.gz')):
  for i,payload in load_records(path):assert i not in receipts;receipts[i]=(path.name,payload)
 assert set(saved)==set(receipts)=={int(r['load_id'])for r in meta}
 functions=[];subprograms=[];pairs=[];deltas=[]
 for m in meta:
  i=int(m['load_id']);row=saved[i];archive,payload=receipts[i];assert {'json','verifier','libbpf'}<=payload.keys()
  actual=dict(id=i,function=row['function'],compiled=True);runner.apply_verdict(actual,json.loads(payload['json']),payload['verifier'].decode(errors='replace'),payload['libbpf'].decode(errors='replace'))
  for k in ['admitted','own_body_verdict','subprogram_verdicts','verifier_message','verifier_instruction','load_verification']:assert actual.get(k)==row.get(k),(i,k)
  obj=gzip.decompress(artifact(a.raw,f'load-objects/{i}.o.gz'));assert sha(obj)==m['object_sha256']
  unit=gzip.decompress(artifact(a.raw,'units/'+m['id']+'.bc.gz'));assert sha(unit)==m['source_unit_sha256']
  local=gzip.decompress((a.raw/'link'/str(i)/'field-authority.tsv.gz').read_bytes());assert sha(local)==m['local_sha256']
  label=''if actual['own_body_verdict']=='admitted'else cause(actual)
  functions.append(dict(load_id=i,source_id=int(m['id']),function=row['function'],arm=m['arm'],compiled=True,own_body_verdict=actual['own_body_verdict'],full_load_admitted=actual['rc']==0,all_ebpf_closure='unmeasured',own_pc=actual.get('verifier_instruction'),load_pc=actual.get('load_verifier_instruction'),saved_stop=actual.get('verifier_message')or actual.get('load_verifier_message')or'',normalized_cause=label,owner=owner(label,[])if label else'',object_sha256=sha(obj),source_unit_sha256=sha(unit),local_sha256=sha(local),added_rows=int(m['added_rows']),receipt_archive=archive,verdict_cached=bool(row.get('verdict_cached'))))
  for sub in actual.get('subprogram_verdicts',[]):subprograms.append(dict(load_id=i,root_function=row['function'],arm=m['arm'],**sub))
 base=fields(gzip.decompress((a.raw/'field-authority.tsv.gz').read_bytes()))
 for name in dict.fromkeys(r['function']for r in functions):
  before,after=[r for r in functions if r['function']==name];assert before['arm']=='before'and after['arm']=='after'
  assert before['object_sha256']==after['object_sha256']and before['source_unit_sha256']==after['source_unit_sha256']
  b=gzip.decompress((a.raw/'link'/str(before['load_id'])/'field-authority.tsv.gz').read_bytes());c=gzip.decompress((a.raw/'link'/str(after['load_id'])/'field-authority.tsv.gz').read_bytes());assert c.startswith(b)
  added=fields(c)-fields(b);assert len(added)==after['added_rows']
  generated=fields(gzip.decompress(artifact(a.raw,'field-analysis/'+str(before['source_id'])+'-after-fields.tsv.gz')))
  for coordinate in sorted(added):
   assert coordinate[0]==name and coordinate in generated and coordinate not in base
   deltas.append(dict(function=name,btf_id=coordinate[1],offset=coordinate[2],size=coordinate[3],exact_generated_source_row=True,absent_from_baseline=True,owning_function_only=True,bytecode_unchanged=True))
  pairs.append(dict(function=name,before=before['own_body_verdict'],after=after['own_body_verdict'],newly_admitted=before['own_body_verdict']!='admitted'and after['own_body_verdict']=='admitted',regressed=before['own_body_verdict']=='admitted'and after['own_body_verdict']!='admitted',before_pc=before['own_pc'],after_pc=after['own_pc'],before_cause=before['normalized_cause'],after_cause=after['normalized_cause'],before_stop=before['saved_stop'],after_stop=after['saved_stop'],same_source_and_prepared_object=True,added_rows=after['added_rows']))
 counts=[];causes=[]
 for arm in ['before','after']:
  selected=[r for r in functions if r['arm']==arm]
  counts.extend(dict(arm=arm,metric=k,value=v)for k,v in dict(prepared=len(selected),compiled=len(selected),own_body_admitted=sum(r['own_body_verdict']=='admitted'for r in selected),full_load_admitted=sum(r['full_load_admitted']for r in selected),all_ebpf_closure='unmeasured').items())
  c=Counter((r['normalized_cause'],r['owner'])for r in selected if r['normalized_cause']);causes.extend(dict(arm=arm,normalized_cause=n,functions=v,owner=o)for(n,o),v in c.most_common())
  causes.extend(dict(arm=arm,normalized_cause=n,functions=0,owner=o)for n,o in [('inline asm','P'),('unimplemented opcode','U'),('dependency not compiled','SC')])
 metrics=unpack(a.raw/'cache-metrics.json.gz');counts.extend(dict(arm='both',metric=k,value=v)for k,v in metrics['operations'].items());counts.extend(dict(arm='both',metric=k,value=v)for k,v in dict(new_guest_boots=len(list((a.raw/'kvm').glob('*.serial.gz'))),cache_scope_seconds=metrics['elapsed_seconds'],replayed_triplets=len(receipts),newly_admitted=sum(r['newly_admitted']for r in pairs),regressed=sum(r['regressed']for r in pairs),source_writes_added=len(deltas),source_or_bytecode_changes=0,entry_execution='unmeasured',canonical_copies=0).items())
 identity=unpack(a.raw/'identity.json.gz');b=identity['base'];context=[dict(field=k,value=v)for k,v in dict(source_compiler=b['git'],image=b['input']['image'],btf=b['input']['btf'],before_field_tool=identity['before_tool_sha256'],after_field_tool=identity['after_tool_sha256'],header=identity['header_sha256'],guest_cpus=4,guest_memory_mb=4096,budget=1000000,inherited_subprogram_cap=2048,upstream_subprogram_cap=256).items()]
 for name,rows in dict(functions=functions,subprograms=subprograms,pairs=pairs,counts=counts,causes=causes,context=context,write_readback=deltas).items():write(a.out,name,rows)
 print(json.dumps(dict(receipts=len(receipts),newly_admitted=sum(r['newly_admitted']for r in pairs),regressed=sum(r['regressed']for r in pairs),new_writes=len(deltas))))
if __name__=='__main__':main()
