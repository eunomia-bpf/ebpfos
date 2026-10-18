#!/usr/bin/env python3
"""Independently replay named verdicts and compare preserved source interfaces."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,sys,tempfile,zipfile
HERE=Path(__file__).resolve().parent

def sha(data):return hashlib.sha256(data).hexdigest()
def unpack(path):return json.loads(gzip.decompress(path.read_bytes()))
def artifact(raw,name):
 p=raw/name
 if p.exists():return p.read_bytes()
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:return z.read('artifacts/'+name)
def write(out,name,rows):
 with(out/(name+'.csv')).open('w')as f:
  fields=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(out/(name+'.csv')).stat().st_size<=1000000

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--runner',type=Path,required=True);p.add_argument('--contracts',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);p.add_argument('--metadata',type=Path,default=HERE/'host-controls.csv');p.add_argument('--triage',type=Path,default=HERE.parent/'hint_triage.py');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 sys.path.insert(0,str(a.runner));import run as runner
 from retention import load_records
 from report import cause,owner
 spec=importlib.util.spec_from_file_location('actual_zero_triage',a.triage);triage=importlib.util.module_from_spec(spec);spec.loader.exec_module(triage)
 spec=importlib.util.spec_from_file_location('contracts',a.contracts);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 metadata=list(csv.DictReader(a.metadata.open()));saved={r['id']:r for r in map(json.loads,gzip.open(a.raw/'per-function.jsonl.gz','rt'))};records={}
 for path in sorted((a.raw/'kvm').glob('*.tar.gz')):
  for index,payload in load_records(path):
   assert index not in records and {'json','verifier','libbpf'}<=payload.keys(),(path,index)
   records[index]=(path.name,payload)
 assert set(saved)==set(records)=={int(r['load_id'])for r in metadata}
 functions=[];subprograms=[];interfaces=[]
 with tempfile.TemporaryDirectory(prefix='wk-null-readback-')as tmp:
  folder=Path(tmp)
  for meta in metadata:
   index=int(meta['load_id']);row=saved[index];archive,payload=records[index]
   actual=dict(id=index,function=row['function'],compiled=True)
   runner.apply_verdict(actual,json.loads(payload['json']),payload['verifier'].decode(errors='replace'),payload['libbpf'].decode(errors='replace'))
   for field in ['admitted','own_body_verdict','subprogram_verdicts','verifier_message','verifier_instruction','load_verification']:
    assert actual.get(field)==row.get(field),(index,field)
   source=gzip.decompress(artifact(a.raw,'derived/'+meta['id']+'-source.o.gz'))
   load=gzip.decompress(artifact(a.raw,f'load-objects/{index}.o.gz'))
   assert sha(load)==meta['object_sha256']
   unit=gzip.decompress(artifact(a.raw,'derived/'+meta['id']+'-source.bc.gz'));assert sha(unit)==meta['source_unit_sha256']
   graphs=[]
   for label,data in [('source',source),('load',load)]:
    path=folder/(label+'.o');path.write_bytes(data);btf=m.BTF(path);graphs.append(btf.functions());btf.close()
   name='__wk_btf_'+row['function'].encode().hex();assert graphs[0][name]==graphs[1][name]
   interfaces.append(dict(load_id=index,function=row['function'],arm=meta['arm'],root_interface_equal=True,root_source_graph=json.dumps(graphs[0][name],sort_keys=True),root_loaded_graph=json.dumps(graphs[1][name],sort_keys=True)))
   failed=dict(actual)
   if actual['own_body_verdict']=='not_checked':failed.update(verifier_message=actual.get('load_verifier_message'),verifier_class=actual.get('load_verifier_class'))
   label=''if actual['own_body_verdict']=='admitted'else cause(failed)
   stop=actual.get('verifier_message')or actual.get('load_verifier_message')or''
   lane='P/WK'if triage.null_argument(stop,payload['verifier'].decode(errors='replace'))else owner(label,[])if label else''
   functions.append(dict(load_id=index,function=row['function'],source_id=int(meta['id']),arm=meta['arm'],compiled=True,own_body_verdict=actual['own_body_verdict'],full_load_admitted=actual['rc']==0,all_ebpf_closure='unmeasured',own_pc=actual.get('verifier_instruction'),load_pc=actual.get('load_verifier_instruction'),saved_stop=stop,normalized_cause=label,owner=lane,receipt_archive=archive,verdict_cached=bool(row.get('verdict_cached')),object_sha256=sha(load),null_calls_projected=int(meta['null_calls_projected'])))
   for r in actual.get('subprogram_verdicts',[]):subprograms.append(dict(load_id=index,root_function=row['function'],arm=meta['arm'],**r))
 pairs=[]
 for name in dict.fromkeys(r['function']for r in functions):
  before,after=[r for r in functions if r['function']==name]
  assert before['arm']=='before'and after['arm']=='after'
  pairs.append(dict(function=name,before=before['own_body_verdict'],after=after['own_body_verdict'],newly_admitted=before['own_body_verdict']!='admitted'and after['own_body_verdict']=='admitted',regressed=before['own_body_verdict']=='admitted'and after['own_body_verdict']!='admitted',before_pc=before['own_pc'],after_pc=after['own_pc'],before_cause=before['normalized_cause'],after_cause=after['normalized_cause'],before_stop=before['saved_stop'],after_stop=after['saved_stop'],same_prepared_object=before['object_sha256']==after['object_sha256'],projected_calls=after['null_calls_projected']))
 metrics=unpack(a.raw/'cache-metrics.json.gz');counts=[];causes=[]
 from collections import Counter
 for arm in ['before','after']:
  selected=[r for r in functions if r['arm']==arm]
  counts.extend(dict(arm=arm,metric=k,value=v)for k,v in dict(prepared=len(selected),compiled=len(selected),own_body_admitted=sum(r['own_body_verdict']=='admitted'for r in selected),full_load_admitted=sum(r['full_load_admitted']for r in selected),all_ebpf_closure='unmeasured').items())
  c=Counter((r['normalized_cause'],r['owner'])for r in selected if r['normalized_cause'])
  causes.extend(dict(arm=arm,normalized_cause=label,functions=n,owner=lane)for(label,lane),n in c.most_common())
  causes.extend(dict(arm=arm,normalized_cause=label,functions=0,owner=lane)for label,lane in [('inline asm','P'),('unimplemented opcode','U'),('dependency not compiled','SC')])
 counts.extend(dict(arm='both',metric=k,value=v)for k,v in metrics['operations'].items())
 counts.extend(dict(arm='both',metric=k,value=v)for k,v in dict(new_guest_boots=len(list((a.raw/'kvm').glob('*.serial.gz'))),cache_scope_seconds=metrics['elapsed_seconds'],replayed_triplets=len(records),newly_admitted=sum(r['newly_admitted']for r in pairs),regressed=sum(r['regressed']for r in pairs),new_linked_names=0,entry_execution='unmeasured',canonical_copies=0).items())
 identity=unpack(a.raw/'identity.json.gz');base=identity['base']
 context=[dict(field=k,value=v)for k,v in dict(source_run='results/wk-open-image-20261018T032107Z',source_compiler=base['git'],image=base['input']['image'],btf=base['input']['btf'],before_plugin=identity['before_plugin_sha256'],after_plugin=identity['after_plugin_sha256'],header=identity['header_sha256'],published_contracts=True,guest_cpus=4,guest_memory_mb=4096,verifier_budget=1000000,inherited_L1_subprogram_cap=2048,upstream_subprogram_cap=256).items()]
 for name,rows in dict(functions=functions,pairs=pairs,subprograms=subprograms,interfaces=interfaces,counts=counts,causes=causes,context=context).items():write(a.out,name,rows)
 print(json.dumps(dict(replayed=len(records),gains=sum(r['newly_admitted']for r in pairs),losses=sum(r['regressed']for r in pairs))))
if __name__=='__main__':main()
