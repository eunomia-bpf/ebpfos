"""Audit emitted call closures using exact P9 objects and actual kernel receipts."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse,csv,gzip,hashlib,json,sys
from tools.common import thread_map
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
    return [dict(scope=label,original_functions=len(names),reused_same_receipt_closures=len(previous&names),freshly_audited_emitted_closures=len(accepted&names),current_emitted_closures=len((previous|accepted)&names),scope_note='canonical source-unit cut; exact current artifact/recipe only; no new linked artifact or native entry credit')for label,names in [('whole image',set(inventory)),('kernel/sched',sched),('VFS fs/*.c',vfs),('BusyBox',busybox)]]


def prior_proofs(sources):
    """Index successful capsules, never name-only credit from another epoch."""
    result={}
    for source in sources:
        paths=[source/'call-free-closure/proofs.json.gz',source/'helper-closure/proofs.json.gz',
               source/'object-closure/proofs.json.gz',*sorted((source/'object-closure').glob('*/proofs.json.gz'))]
        for path in paths:
            if not path.is_file():continue
            for proof in json.loads(gzip.decompress(path.read_bytes())):
                # Failed singleton audits also retain diagnostic capsules.
                # Only successes have their independent LLVM readback.
                if not proof.get('LLVM')or not proof.get('verdict_cache_key'):continue
                result[(proof['function'],proof['verdict_cache_key'])]=(proof,path)
    return result


def reusable(proof,function,recipe,load,verifier):
    return (proof.get('function')==function and proof.get('verdict_recipe')==recipe
            and proof.get('load_object_SHA256')==recipe['object']
            and load.get('rc')==0 and load.get('stage')=='load'
            and proof.get('verifier_SHA256')==hashlib.sha256(verifier).hexdigest())


def reused_readback(function,helpers):
    return dict(function=function,closed_bodies=helpers+1,real_helpers=helpers,
                result='same actual loaded object/recipe and exact global-verdict receipt',
                new_compiler_calls=0,new_KVM_calls=0)


def published_rows(source):
    publication=source/'stream-publication.json.gz'
    if not publication.is_file():
        with gzip.open(source/'per-function.jsonl.gz','rt')as stream:return list(map(json.loads,stream)),None
    snapshot=json.loads(gzip.decompress(publication.read_bytes()))
    rows=[]
    for index in range(snapshot['batch']+1):
        with gzip.open(source/'batches'/f'{index:04d}'/'per-function.jsonl.gz','rt')as stream:
            rows.extend(map(json.loads,stream))
    if len(rows)!=snapshot['counts']['completed']:raise ValueError('published prefix row count differs')
    return rows,snapshot


def audit_classes(records):
    def normalized(s):
        if s.startswith('callee body not compiled:'):return 'dependency not compiled'
        if s.startswith('callee not a global subprogram:'):return 'callee not a global subprogram'
        return s
    counts=Counter(normalized(r['status'])for r in records if not r['emitted_closure_complete'])
    return [dict(cause=k,functions=v,scope='closure audit first stop; not a new compiler/verifier rejection')for k,v in counts.most_common()]


def measure(source,out,jobs=4,raw_subdir=None,reuse_from=()):
    root=Path(__file__).resolve().parents[3]
    sys.path.insert(0,str(root))
    from runtime.measure.measurement import table
    source=source.resolve();out.mkdir(parents=True,exist_ok=True)
    raw=source/'object-closure'/(out.name if raw_subdir is None else raw_subdir)
    raw.mkdir(parents=True,exist_ok=True)
    with Path('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv').open()as f:
        inventory={r['function']:r for r in csv.DictReader(f,delimiter='\t')}
    with gzip.open(source/'functions.tsv.gz','rt')as f:
        dependencies={r['function']:r for r in csv.DictReader(f,delimiter='\t')}
    rows,snapshot=published_rows(source)
    prior=prior_proofs([source,*map(Path,reuse_from)])
    selected=[r for r in rows if r['function']in inventory and complete_loaded(r)and r.get('own_body_verdict')=='admitted']
    inputs={}
    for p in sorted((source/'batches').glob('*/verdict-cache-inputs.json.gz')):
        context=json.loads(gzip.decompress(p.read_bytes()))
        for index in context['objects']:inputs[int(index)]=(p,context)
    cache=Cache(root/'results/wk-cache',raw)
    def one(row):
        name,index=row['function'],row['id']
        record=dict(function=name,id=index,compiled=1,own_body_admitted=1,complete_load_admitted=1,emitted_closure_complete=0,reused_same_receipt=0,real_helpers=0,root_bytes=0,status='not established')
        try:
            path,context=inputs[index];identity=context['objects'][str(index)]
            obj=cache.read_blob(identity)
            recipe=dict(object=identity,image=context['image'],btf=context['btf'],loader=context['loader'],protocol=context.get('object_protocols',{}).get(str(index),context['protocol']))
            key=verdict_key(obj,recipe['image'],recipe['btf'],recipe['loader'],recipe['protocol'])
            if key!=row['verdict_cache_key']:raise ValueError('actual loaded-object recipe mismatch')
            saved=cache.read(key)
            if saved is None:raise ValueError('actual verifier receipt unavailable')
            header,payload=saved
            load=json.loads(payload['json'])
            old=prior.get((name,key))
            if old and reusable(old[0],name,recipe,load,payload['verifier']):
                proof=dict(old[0]);bodies=proof.get('bodies')
                record.update(emitted_closure_complete=1,reused_same_receipt=1,real_helpers=len(bodies)-1 if bodies else 0,
                    root_bytes=bodies[name]['shape']['root_bytes']if bodies else proof['shape']['root_bytes'],
                    status='same loaded object and exact admitted verifier receipt; prior closure audit reused')
                proof.update(reused_closure_capsule=str(old[1].relative_to(root)))
                return record,proof,reused_readback(name,record['real_helpers'])
            proof=audit_bodies(obj,dict(function=name,source_facts=inventory[name],source_dependencies=dependencies[name]),load,payload['verifier'].decode())
            proof.update(load_object_SHA256=identity,verdict_cache_key=key,verdict_recipe=recipe,verifier_SHA256=hashlib.sha256(payload['verifier']).hexdigest(),verdict_origin=header['origin']['run'],verdict_input=str(path.relative_to(root)),scope='emitted artifact closure after normal compiler lowering; no source-callee independence or linked-artifact claim')
            independent=replay_bodies(proof)
            record.update(emitted_closure_complete=1,real_helpers=len(proof['bodies'])-1,root_bytes=proof['bodies'][name]['shape']['root_bytes'],status='actual emitted graph closed; independent LLVM replay agrees')
            return record,proof,independent
        except(ValueError,KeyError,FileNotFoundError,AssertionError)as error:
            record['status']=str(error)or type(error).__name__
            return record,None,None
    proofs=[];records=[];replays=[]
    with thread_map(one, selected, jobs=jobs) as mapped_results:
        for i,(record,proof,replay)in enumerate(mapped_results,1):
            records.append(record)
            if proof:proofs.append(proof);replays.append(replay)
            if i%100==0:print(json.dumps(dict(examined=i,total=len(selected),established_current_emitted_closures=len(proofs))),flush=True)
    previous={r['function']for r in records if r['emitted_closure_complete']and r['reused_same_receipt']}
    accepted={r['function']for r in records if r['emitted_closure_complete']and not r['reused_same_receipt']}
    assert not accepted&previous
    counts=dict(published_originals=len(rows),current_complete_loads_examined=len(selected),reused_same_receipt_closures=len(previous),freshly_audited_emitted_closures=len(accepted),current_emitted_closures=len(previous|accepted),remaining_without_established_closure=len(inventory)-len(previous|accepted),real_helper_instances=sum(r['real_helpers']for r in records),new_original_compiles=0,new_KVM_calls=0,new_links=0)
    # Preserve finished analysis before a CSV/schema error can discard it.
    for name,value in [('input-snapshot',dict(publication=snapshot,counts=counts)),
                       ('proofs',proofs),('records',records),('replays',replays)]:
        (raw/(name+'.json.gz')).write_bytes(gzip.compress(json.dumps(value).encode(),mtime=0))
    table(out,'functions',records)
    table(out,'independent-readback',replays or[dict(result='no additional emitted closure established',new_compiler_calls=0,new_KVM_calls=0)])
    table(out,'audit-stops',audit_classes(records))
    missing=Counter(r['status'].split(': ',1)[1]for r in records if r['status'].startswith('callee body not compiled: '))
    table(out,'missing-body-first-stops',[dict(callee=k,functions_blocked=v,scope='first missing emitted body only; other stops censored; no transitive/source-graph inference')for k,v in missing.most_common()])
    table(out,'scopes',closure_scopes(root,inventory,previous,accepted))
    table(out,'counts',[counts])
    for p in [Path(__file__),Path(__file__).with_name('helper_closure.py'),Path(__file__).with_name('read_helper_closure.py'),Path(__file__).with_name('call_free_closure.py')]:
        (raw/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes(),mtime=0))
    return dict(counts,raw=str(raw),out=str(out))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--jobs',type=int,default=4);p.add_argument('--raw-subdir',type=Path);p.add_argument('--reuse-from',type=Path,action='append',default=[]);a=p.parse_args()
    print(json.dumps(measure(a.source,a.out,a.jobs,a.raw_subdir,a.reuse_from)),flush=True)
