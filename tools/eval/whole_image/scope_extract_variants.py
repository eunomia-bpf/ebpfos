#!/usr/bin/env python3
"""Extract changed prepared functions with the baseline's real unit reader."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['baseline','before','after','reader','work','raw']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--calls',type=Path)
    p.add_argument('--arguments',type=Path)
    p.add_argument('--option',choices=['A','B','C'],default='C')
    p.add_argument('--jobs',type=int,default=1)
    a=p.parse_args();work=a.work.resolve();raw=a.raw.resolve()
    if work.is_relative_to('/workspaces'):p.error('compiler scratch must be on node disk')
    work.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True)
    identity=json.load(gzip.open(a.baseline/'identity.json.gz','rt'))
    if hashlib.file_digest(a.reader.open('rb'),'sha256').hexdigest()!=identity['compiler']['units']:
        raise ValueError('unit reader must match the actual baseline')
    with gzip.open(a.baseline/'functions.tsv.gz','rt')as stream:inventory=list(csv.DictReader(stream,delimiter='\t'))
    by={r['function']:r for r in inventory}
    if a.option=='C':
        if not a.calls:p.error('C requires --calls')
        data=json.load(gzip.open(a.calls,'rt'))
        changed={r['function']for r in data['calls']if r['status']=='candidate_emitted'}
    else:
        if not a.arguments:p.error('A/B requires --arguments')
        with gzip.open(a.arguments,'rt')as stream:
            changed={r['function']for line in stream if (r:=json.loads(line)).get('changed_arguments')}
    # Generated callbacks/recursion copies can be retained inside their real
    # caller's unit. Include their callers; ordinary callees remain imports.
    # The source denominator comes from the original inventory, not a name
    # prefix: generated helpers may use any compiler-selected spelling.
    with gzip.open(a.baseline/'source-names.gz','rt')as stream:
        original_names={line.split('\t',1)[0] for line in stream if '\t' in line}
    if len(original_names)!=20965:raise ValueError('baseline original inventory unavailable')
    auxiliary=set(by)-original_names
    selected=set(changed);pending=changed&auxiliary
    if a.option!='C':
        # Argument contracts also change imported declarations. Compare the
        # real caller inputs rather than assuming those imports are unchanged.
        selected|={r['function']for r in inventory if set(r['callees'].split(','))&changed}
        pending=selected&auxiliary
    while pending:
        callers={r['function']for r in inventory if set(r['callees'].split(','))&pending}
        new=callers-selected;selected|=callers;pending=new&auxiliary
    cached=[]
    for arm,path in [('before',a.before),(a.option,a.after)]:
        folder=work/arm;folder.mkdir(exist_ok=True)
        missing=[]
        for name in sorted(selected):
            index=str(by[name]['id']);receipt=a.baseline/'rows'/(index+'.json.gz')
            target=folder/(index+'.bc')
            if arm=='before'and receipt.is_file():
                row=json.load(gzip.open(receipt,'rt'));digest=row['input_ir_hash']
                blob=a.baseline.parent/'wk-cache/blobs'/digest[:2]/(digest+'.gz')
                if row['function']!=name:raise ValueError('baseline name mismatch')
                if target.is_file()and hashlib.file_digest(target.open('rb'),'sha256').hexdigest()==digest:
                    cached.append(dict(id=index,SHA256=digest,origin='existing matched input'));continue
                if blob.is_file():
                    data=gzip.decompress(blob.read_bytes())
                    if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('baseline input blob mismatch')
                    target.write_bytes(data);cached.append(dict(id=index,SHA256=digest,origin=str(blob)));continue
            missing.append(index)
        if not missing:continue
        ids=','.join(missing)
        def extract(shard):
            argv=[str(a.reader.resolve()),'--input',str(path.resolve()),'--out',str(folder),'--select='+ids,
                  '--shards='+str(a.jobs),'--shard='+str(shard)]
            q=subprocess.run(argv,capture_output=True)
            (raw/(arm+'-'+str(shard)+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,returncode=q.returncode,
                stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace'))).encode(),mtime=0));q.check_returncode()
        with ThreadPoolExecutor(max_workers=a.jobs)as pool:list(pool.map(extract,range(a.jobs)))
    (raw/'baseline-inputs.json.gz').write_bytes(gzip.compress(json.dumps(cached).encode(),mtime=0))
    table=[]
    for name in sorted(selected,key=lambda n:int(by[n]['id'])):
        index=str(by[name]['id']);before=work/'before'/(index+'.bc');after=work/a.option/(index+'.bc')
        table.append(dict(id=index,function=name,original=name in original_names,
            before_SHA256=hashlib.file_digest(before.open('rb'),'sha256').hexdigest(),
            **{a.option+'_SHA256':hashlib.file_digest(after.open('rb'),'sha256').hexdigest()}))
    with(raw/'inputs.csv').open('w')as stream:
        w=csv.DictWriter(stream,list(table[0]),lineterminator='\n');w.writeheader();w.writerows(table)
    print(json.dumps(dict(changed_definitions=len(changed),selected_units=len(selected))),flush=True)


if __name__=='__main__':main()
