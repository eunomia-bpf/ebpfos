#!/usr/bin/env python3
"""Read independent arm receipts and emitted BTF; never merge names across arms."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,sys,tempfile,zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def unpack(path):
    return json.loads(gzip.decompress(path.read_bytes()))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def artifact(raw,name):
    path=raw/name
    if path.is_file():return path.read_bytes()
    with zipfile.ZipFile(raw/'replay-inputs.zip')as archive:return archive.read('artifacts/'+name)

def write(out,name,rows):
    path=out/(name+'.csv')
    with path.open('w')as f:
        fields=list(dict.fromkeys(k for row in rows for k in row))
        w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
    assert path.stat().st_size<=1000000

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('raw',type=Path);p.add_argument('--out',type=Path,default=HERE)
    p.add_argument('--runner',type=Path,required=True)
    p.add_argument('--contracts',type=Path,default=HERE.parent/'caller-input-replay/contract_readback.py')
    p.add_argument('--metadata',type=Path,default=HERE/'host-controls.csv')
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(args.runner));import run as runner
    from retention import load_records
    spec=importlib.util.spec_from_file_location('contracts',args.contracts)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);BTF=module.BTF
    controls=list(csv.DictReader(args.metadata.open()))
    saved={r['id']:r for r in map(json.loads,gzip.open(args.raw/'per-function.jsonl.gz','rt'))}
    records={}
    for archive in sorted((args.raw/'kvm').glob('*.tar.gz')):
        for index,payload in load_records(archive):
            assert {'json','verifier','libbpf'}<=payload.keys(),(archive,index)
            assert index not in records,index
            records[index]=(archive.name,payload)
    assert set(records)==set(saved)==set(range(16))
    functions=[];subprograms=[];interfaces=[];pairs=[]
    with tempfile.TemporaryDirectory(prefix='wk-published-graphs-')as folder:
        folder=Path(folder)
        for meta in controls:
            index=int(meta['load_id']);row=saved[index];archive,payload=records[index]
            actual=dict(id=index,function=meta['function'],compiled=True)
            raw=payload['verifier'].decode(errors='replace')
            runner.apply_verdict(actual,json.loads(payload['json']),raw,payload['libbpf'].decode(errors='replace'))
            for field in ['admitted','own_body_verdict','subprogram_verdicts','verifier_message','verifier_instruction','load_verification']:
                assert actual.get(field)==row.get(field),(index,field)
            functions.append(dict(load_id=index,function=row['function'],arm=meta['arm'],compiled=True,
                own_body_verdict=actual['own_body_verdict'],full_load_admitted=actual['rc']==0,
                all_ebpf_closure='unmeasured',own_pc=actual.get('verifier_instruction'),
                own_message=actual.get('verifier_message'),load_pc=actual.get('load_verifier_instruction'),
                receipt_archive=archive,verdict_cached=bool(row.get('verdict_cached')),
                interfaces_match_source=meta['interfaces_match_published_source']))
            subprograms.extend(dict(load_id=index,arm=meta['arm'],**check)for check in actual['subprogram_verdicts'])
            original=folder/'original.o';original.write_bytes(gzip.decompress(artifact(args.raw,f"derived/{meta['source_id']}-source.o.gz")))
            loaded=folder/'loaded.o';data=gzip.decompress(artifact(args.raw,f'load-objects/{index}.o.gz'));loaded.write_bytes(data)
            assert sha(data)==meta['object_sha256']
            source_btf=BTF(original);loaded_btf=BTF(loaded)
            source=source_btf.functions();output=loaded_btf.functions()
            changes=0
            for name,graph in sorted(source.items()):
                same=graph==output.get(name);changes+=not same
                # Full reachable graph includes nominal records, parameter/type tags and linkage.
                interfaces.append(dict(load_id=index,arm=meta['arm'],function=row['function'],emitted_function=name,
                    graph_matches_source=same,source_graph_sha256=sha(json.dumps(graph).encode()),
                    prepared_graph_sha256=sha(json.dumps(output.get(name)).encode()),
                    source_function_tags=json.dumps(graph[0][-1]),prepared_function_tags=json.dumps(output[name][0][-1])))
            source_btf.close();loaded_btf.close()
            assert len(source)==int(meta['emitted_source_prototypes'])
            assert changes==int(meta['changed_source_prototypes'])
            if meta['arm']=='published':assert changes==0
            diff=gzip.decompress((args.raw/'host'/f"{meta['source_id']}-{meta['arm']}-body-diff.json.gz").read_bytes()).splitlines()[0]
            assert json.loads(diff)['rc']==0
    for prediction,published in zip(functions[::2],functions[1::2]):
        assert prediction['function']==published['function']
        pairs.append(dict(function=prediction['function'],prediction_own=prediction['own_body_verdict'],
            published_own=published['own_body_verdict'],prediction_pc=prediction['own_pc'],published_pc=published['own_pc'],
            prediction_interfaces_match_source=prediction['interfaces_match_source'],
            published_interfaces_match_source=published['interfaces_match_source'],
            owner='U / V'if prediction['own_body_verdict']!=published['own_body_verdict']else''))
    metrics=unpack(args.raw/'cache-metrics.json.gz');inputs=unpack(args.raw/'verdict-cache-inputs.json.gz')
    counts=[]
    for arm in ['prediction','published']:
        selected=[r for r in functions if r['arm']==arm]
        counts.extend(dict(arm=arm,metric=m,value=v)for m,v in dict(prepared=8,
            own_body_admitted=sum(r['own_body_verdict']=='admitted'for r in selected),
            full_load_admitted=sum(r['full_load_admitted']for r in selected),all_ebpf_closure='unmeasured').items())
    counts.extend(dict(arm='both',metric=m,value=v)for m,v in metrics['operations'].items())
    counts.extend([dict(arm='both',metric='elapsed_cache_scope_seconds',value=metrics['elapsed_seconds']),
        dict(arm='both',metric='new_guest_boots',value=len(list((args.raw/'kvm').glob('*.serial.gz')))),
        dict(arm='both',metric='source_body_diffs_pass',value=len(controls)),
        dict(arm='both',metric='independent_receipts_replayed',value=len(records))])
    context=[dict(key=k,value=json.dumps(v,sort_keys=True))for k,v in inputs.items()if k not in ['objects','object_protocols']]
    context.extend(dict(key='object_protocol_'+k,value=json.dumps(v,sort_keys=True))for k,v in inputs['object_protocols'].items())
    for name,rows in [('functions',functions),('subprograms',subprograms),('interfaces',interfaces),('pairs',pairs),('counts',counts),('context',context)]:write(args.out,name,rows)
    write(args.out,'causes',[dict(arm='published',normalized_cause='Must be referenced or trusted',functions=1,owner='U / V',
        triage='missing valid trust contract; do not strengthen published input during measurement')])
    print(json.dumps(dict(receipts=len(records),source_body_diffs=len(controls),interface_graphs=len(interfaces),
        published_graphs_match_source=True,prediction_changes=sum(not r['graph_matches_source']for r in interfaces),
        own_admitted=sum(r['own_body_verdict']=='admitted'for r in functions),operations=metrics['operations'])),flush=True)

if __name__=='__main__':main()
