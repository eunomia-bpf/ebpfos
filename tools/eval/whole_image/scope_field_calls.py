#!/usr/bin/env python3
"""Inspect every compiled original's source for open typed field calls.

The C++ compiler emits experimental variants. This is no admission test;
native entries are not registered and the default compiler is unchanged.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['config','work','raw','report','tool','source-btf']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--read-saved',action='store_true')
    p.add_argument('--before-preparation',type=Path,help='Inspect original source image before guarded dispatch lowering')
    p.add_argument('--prepared-all',action='store_true',help='Include failed originals in the prepared-unit scan')
    a=p.parse_args();config=json.loads(a.config.read_text());source=Path(config['source_run']).resolve()
    work=a.work.resolve();raw=a.raw.resolve();report=a.report.resolve()
    if work.is_relative_to('/workspaces'):p.error('compiler scratch must be on node disk')
    work.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True);report.mkdir(parents=True,exist_ok=True)
    originals=[]
    with gzip.open(source/'per-function.jsonl.gz','rt')as stream:
        for line in stream:
            row=json.loads(line)
            if row['compiled'] or a.before_preparation or a.prepared_all:
                originals.append({key:row[key]for key in ['id','function','input_ir_hash','compiled','compiler_stage']})
    label='C-prepared-all'if a.prepared_all else'C'
    jobs=config.get('jobs',8);targets=work/label;targets.mkdir(exist_ok=True)
    def shard(number):
        saved=raw/f'{label}-{number}.jsonl.gz'
        if not a.read_saved:
            manifest=work/f'{label}-manifest-{number}.tsv';lines=[]
            for row in originals[number::jobs]:
                digest=row['input_ir_hash'];blob=source.parent/'wk-cache/blobs'/digest[:2]/(digest+'.gz')
                if not blob.is_file():raise FileNotFoundError(blob)
                lines.append(f"{row['id']}\t{row['function']}\t{blob}\n")
            manifest.write_text(''.join(lines))
            argv=[str(a.tool.resolve()),'--batch',str(a.source_btf.resolve()),str(Path(config['image_btf']).resolve()),str(manifest),str(targets)]
            q=subprocess.run(argv,capture_output=True)
            saved.write_bytes(gzip.compress(q.stdout,mtime=0))
            (raw/f'{label}-{number}.stderr.gz').write_bytes(gzip.compress(q.stderr,mtime=0))
            (raw/f'{label}-{number}.command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,returncode=q.returncode)).encode(),mtime=0))
            q.check_returncode()
        return [json.loads(line)for line in gzip.open(saved,'rt')]
    if a.before_preparation:
        saved=raw/'C-before-preparation';saved.mkdir(exist_ok=True);target=work/'C-before-preparation';target.mkdir(exist_ok=True)
        if not a.read_saved:
            argv=[str(a.tool.resolve()),str(a.before_preparation.resolve()),str(a.source_btf.resolve()),
                str(target/'compiled.bc'),str(target/'native.bc'),str(target/'calls.json'),str(Path(config['image_btf']).resolve())]
            q=subprocess.run(argv,capture_output=True)
            (saved/'run.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,returncode=q.returncode,
                stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace'))).encode(),mtime=0))
            q.check_returncode()
            (saved/'calls.json.gz').write_bytes(gzip.compress((target/'calls.json').read_bytes(),mtime=0))
        data=json.load(gzip.open(saved/'calls.json.gz','rt'));defined=set(data['defined_functions'])
        missing={r['function']for r in originals}-defined
        if missing:raise ValueError('compiled originals absent from source image: '+str(sorted(missing)))
        by={r['function']:[]for r in originals}
        for call in data['calls']:
            if call['function']in by:by[call['function']].append(call)
        rows=[dict(id=r['id'],function=r['function'],calls=by[r['function']],
            changed_calls=sum(c['status']=='candidate_emitted'for c in by[r['function']]),
            native_entries=len({c['entry']for c in by[r['function']]if c['status']=='candidate_emitted'}))for r in originals]
        prefix='C-source'
    else:
        with ThreadPoolExecutor(max_workers=jobs)as pool:rows=[r for part in pool.map(shard,range(jobs))for r in part]
        prefix='C-prepared-all'if a.prepared_all else'C-prepared'
    if len(rows)!=len(originals) or {str(r['id']):r['function']for r in rows}!={str(r['id']):r['function']for r in originals}:
        raise ValueError('C scan must retain every compiled original exactly once')
    compact=[];reasons=Counter();baseline={str(r['id']):r for r in originals}
    for row in sorted(rows,key=lambda r:int(r['id'])):
        own=[call for call in row['calls']if call['function']==row['function']]
        reasons.update(c.get('reason','candidate_emitted')for c in own)
        compact.append(dict(id=row['id'],function=row['function'],source_indirect_calls=len(own),
            compiled=baseline[str(row['id'])]['compiled'],compiler_stage=baseline[str(row['id'])]['compiler_stage'],
            C_candidate_calls=sum(c['status']=='candidate_emitted'for c in own),
            unit_candidate_calls=row['changed_calls'],unit_native_entries=row['native_entries'],registered=False))
    columns=list(compact[0])
    for offset in range(0,len(compact),4000):
        with(report/f'{prefix}-field-calls-{offset//4000:02d}.csv').open('w')as stream:
            writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(compact[offset:offset+4000])
    summary=dict(originals=len(rows),compiled_originals=sum(r['compiled']for r in compact),C_candidate_functions=sum(bool(r['C_candidate_calls'])for r in compact),
        C_candidate_compiled_functions=sum(bool(r['C_candidate_calls'])and r['compiled']for r in compact),
        C_candidate_uncompiled_stages=dict(Counter(r['compiler_stage']for r in compact if r['C_candidate_calls']and not r['compiled'])),
        C_candidate_calls=sum(r['C_candidate_calls']for r in compact),source_indirect_calls=sum(r['source_indirect_calls']for r in compact),
        call_statuses=dict(reasons),registered=False,admission_gain_measured=False,new_KVM_runs=0,default_pipeline_changed=False)
    if a.before_preparation:
        summary['source_IR_sha256']=hashlib.file_digest(a.before_preparation.open('rb'),'sha256').hexdigest()
        summary['all_source_changed_calls']=data['changed_calls'];summary['all_source_native_entries']=data['native_entries']
    (raw/(prefix+'-summary.json.gz')).write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
