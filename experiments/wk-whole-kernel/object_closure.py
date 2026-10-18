"""Audit emitted call closures using exact P9 objects and actual kernel receipts."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse,csv,gzip,hashlib,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cache import Cache,verdict_key
from call_free_closure import complete_loaded
from helper_closure import audit_bodies
from read_helper_closure import replay_bodies


def closure_scopes(root,inventory,previous,accepted):
    with(root/'experiments/wk-module-cut/large-members.csv').open()as f:cuts=list(csv.DictReader(f))
    sched={r['function']for r in cuts if r['module']=='kernel/sched'}
    vfs={r['function']for r in cuts if r['module']=='fs/*.c'}
    with(root/'experiments/m2-busybox-set/canonical-executed.tsv').open()as f:busybox={r['function']for r in csv.DictReader(f,delimiter='\t')}
    assert (len(sched),len(vfs),len(busybox))==(827,1684,1012)
    return [dict(scope=label,original_functions=len(names),previous_source_leaf_closures=len(previous&names),additional_emitted_closures=len(accepted&names),combined_emitted_closures=len((previous|accepted)&names),scope_note='canonical source-unit cut; exact artifact/recipe only; no new linked artifact or native entry credit')for label,names in [('whole image',set(inventory)),('kernel/sched',sched),('VFS fs/*.c',vfs),('BusyBox',busybox)]]


def audit_classes(records):
    def normalized(s):
        if s.startswith('callee body not compiled:'):return 'dependency not compiled'
        if s.startswith('callee not a global subprogram:'):return 'callee not a global subprogram'
        return s
    counts=Counter(normalized(r['status'])for r in records if not r['emitted_closure_complete'])
    return [dict(cause=k,functions=v,scope='closure audit first stop; not a new compiler/verifier rejection')for k,v in counts.most_common()]


def measure(source,out,jobs=4,raw_subdir=None):
    root=Path(__file__).resolve().parents[2]
    sys.path.insert(0,str(root))
    from runtime.measurement import table,table_rows
    source=source.resolve();out.mkdir(parents=True,exist_ok=True)
    raw=source/'object-closure'/(out.name if raw_subdir is None else raw_subdir)
    raw.mkdir(parents=True,exist_ok=True)
    with Path('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv').open()as f:
        inventory={r['function']:r for r in csv.DictReader(f,delimiter='\t')}
    with gzip.open(source/'functions.tsv.gz','rt')as f:
        dependencies={r['function']:r for r in csv.DictReader(f,delimiter='\t')}
    with gzip.open(source/'per-function.jsonl.gz','rt')as f:rows=list(map(json.loads,f))
    previous=set()
    for folder in ['wk-call-free-closures-20261018T1536Z','wk-real-helper-closures-20261018T1640Z']:
        previous.update(r['function']for r in table_rows(root/'docs/history/wk-runs'/folder,'functions')if r['closure_complete']=='1')
    selected=[r for r in rows if complete_loaded(r)and r.get('own_body_verdict')=='admitted'and r['function']not in previous]
    inputs={}
    for p in sorted((source/'batches').glob('*/verdict-cache-inputs.json.gz')):
        context=json.loads(gzip.decompress(p.read_bytes()))
        for index in context['objects']:inputs[int(index)]=(p,context)
    cache=Cache(root/'results/wk-cache',raw)
    def one(row):
        name,index=row['function'],row['id']
        record=dict(function=name,id=index,compiled=1,own_body_admitted=1,complete_load_admitted=1,emitted_closure_complete=0,real_helpers=0,root_bytes=0,status='not established')
        try:
            path,context=inputs[index];identity=context['objects'][str(index)]
            obj=cache.read_blob(identity)
            recipe=dict(object=identity,image=context['image'],btf=context['btf'],loader=context['loader'],protocol=context.get('object_protocols',{}).get(str(index),context['protocol']))
            key=verdict_key(obj,recipe['image'],recipe['btf'],recipe['loader'],recipe['protocol'])
            if key!=row['verdict_cache_key']:raise ValueError('actual loaded-object recipe mismatch')
            saved=cache.read(key)
            if saved is None:raise ValueError('actual verifier receipt unavailable')
            header,payload=saved
            proof=audit_bodies(obj,dict(function=name,source_facts=inventory[name],source_dependencies=dependencies[name]),json.loads(payload['json']),payload['verifier'].decode())
            proof.update(load_object_SHA256=identity,verdict_cache_key=key,verdict_recipe=recipe,verifier_SHA256=hashlib.sha256(payload['verifier']).hexdigest(),verdict_origin=header['origin']['run'],verdict_input=str(path.relative_to(root)),scope='emitted artifact closure after normal compiler lowering; no source-callee independence or linked-artifact claim')
            independent=replay_bodies(proof)
            record.update(emitted_closure_complete=1,real_helpers=len(proof['bodies'])-1,root_bytes=proof['bodies'][name]['shape']['root_bytes'],status='actual emitted graph closed; independent LLVM replay agrees')
            return record,proof,independent
        except(ValueError,KeyError,FileNotFoundError,AssertionError)as error:
            record['status']=str(error)or type(error).__name__
            return record,None,None
    proofs=[];records=[];replays=[]
    with ThreadPoolExecutor(max_workers=jobs)as pool:
        for i,(record,proof,replay)in enumerate(pool.map(one,selected),1):
            records.append(record)
            if proof:proofs.append(proof);replays.append(replay)
            if i%100==0:print(json.dumps(dict(examined=i,total=len(selected),new_emitted_closures=len(proofs))),flush=True)
    accepted={r['function']for r in records if r['emitted_closure_complete']}
    assert not accepted&previous
    table(out,'functions',records)
    table(out,'independent-readback',replays or[dict(result='no additional emitted closure established',new_compiler_calls=0,new_KVM_calls=0)])
    table(out,'audit-stops',audit_classes(records))
    missing=Counter(r['status'].split(': ',1)[1]for r in records if r['status'].startswith('callee body not compiled: '))
    table(out,'missing-body-first-stops',[dict(callee=k,functions_blocked=v,scope='first missing emitted body only; other stops censored; no transitive/source-graph inference')for k,v in missing.most_common()])
    table(out,'scopes',closure_scopes(root,inventory,previous,accepted))
    table(out,'counts',[dict(prior_closures=len(previous),examined_additional_complete_loads=len(selected),additional_emitted_closures=len(accepted),combined_emitted_closures=len(previous|accepted),remaining_without_established_closure=len(inventory)-len(previous|accepted),real_helper_instances=sum(r['real_helpers']for r in records),new_original_compiles=0,new_KVM_calls=0,new_links=0)])
    (raw/'proofs.json.gz').write_bytes(gzip.compress(json.dumps(proofs).encode(),mtime=0))
    (raw/'records.json.gz').write_bytes(gzip.compress(json.dumps(records).encode(),mtime=0))
    for p in [Path(__file__),Path(__file__).with_name('helper_closure.py'),Path(__file__).with_name('read_helper_closure.py'),Path(__file__).with_name('call_free_closure.py')]:
        (raw/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes(),mtime=0))
    return dict(examined=len(records),additional_emitted_closures=len(accepted),combined_emitted_closures=len(previous|accepted),raw=str(raw),out=str(out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--jobs',type=int,default=4);p.add_argument('--raw-subdir',type=Path);a=p.parse_args()
    print(json.dumps(measure(a.source,a.out,a.jobs,a.raw_subdir)),flush=True)
