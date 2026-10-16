#!/usr/bin/env python3
"""Recover same-run final typed module inputs from offline compiler receipts."""
import argparse,collections,gzip,hashlib,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from cache import Cache,gc_guard

def recover(run,cache_root,out):
    run,cache_root,out=map(lambda p:Path(p).resolve(),[run,cache_root,out]);out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(run/'module-sources.zip')as archive:members=json.loads(archive.read('manifest.json'))
    with gzip.open(run/'per-function.jsonl.gz','rt')as stream:rows={r['function']:r for r in map(json.loads,stream)}
    metrics=json.loads(gzip.decompress((run/'cache-metrics.json.gz').read_bytes()))
    wanted={r['function']:r for r in members if r['status']=='missing'}
    candidates=collections.defaultdict(dict);counts=collections.Counter()
    cache=Cache(cache_root,out/('rt-module-recovery-'+run.parent.name))
    try:
        for key in metrics['records']:
            with gc_guard(cache.root):
                try:
                    with zipfile.ZipFile(cache.path('records',key,'.zip'))as archive:record=json.loads(archive.read('record.json'))
                except FileNotFoundError:continue
                if record.get('kind')!='function-compilation':continue
                row=record.get('row',{});name=row.get('function');target=wanted.get(name)
                if not target or not row.get('compiled'):continue
                # Load-prepared object hashes describe another pipeline stage.
                # The actual same-run terminal receipt identifies its final IR.
                if record.get('origin')!=str(run) or row.get('id')!=target['id'] or row.get('input_ir_hash')!=rows[name].get('input_ir_hash'):
                    counts['different_origin_or_input']+=1;continue
                identity=record.get('outputs',{}).get('unit')
                if not identity:continue
                cache.pin([identity],guarded=True)
            try:packed=cache.read_packed_blob(identity)
            except FileNotFoundError:counts['missing_blob']+=1;continue
            data=gzip.decompress(packed)
            if hashlib.sha256(data).hexdigest()!=identity:raise ValueError('invalid compiler output')
            candidates[name][identity]=(packed,key)
        recovered=[]
        with zipfile.ZipFile(run/'module-sources.zip')as source,zipfile.ZipFile(out/'module-sources.zip','w',compression=zipfile.ZIP_STORED)as target:
            for row in members:
                row=dict(row)
                if row['status']=='retained':target.writestr(row['member'],source.read(row['member']))
                elif row['status']=='missing' and len(candidates[row['function']])==1:
                    identity,(packed,key)=next(iter(candidates[row['function']].items()))
                    row.update(status='retained',ir_sha256=identity,compressed_bytes=len(packed))
                    target.writestr(row['member'],packed)
                    recovered.append(dict(function=row['function'],id=row['id'],ir_sha256=identity,receipt=key,source_run=str(run)))
                elif len(candidates[row['function']])>1:counts['ambiguous_final_units']+=1
                row['recovered_from_cache']=any(r['function']==row['function']for r in recovered)
                row_index=next(i for i,r in enumerate(members)if r['function']==row['function']);members[row_index]=row
            target.writestr('manifest.json',json.dumps(members))
        summary=dict(required=len(members),recovered=len(recovered),retained=sum(r['status']=='retained'for r in members),
            missing=sum(r['status']=='missing'for r in members),not_compiled=sum(r['status']=='not_compiled'for r in members),
            compiler_calls=0,kvm_calls=0,**counts)
        (out/'recovered.json.gz').write_bytes(gzip.compress(json.dumps(recovered).encode()))
        (out/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()));return summary
    finally:cache.close(complete=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['run','cache','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();print(json.dumps(recover(a.run,a.cache,a.out)),flush=True)
if __name__=='__main__':main()
