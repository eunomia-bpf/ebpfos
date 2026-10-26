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
import shutil
import time
import os


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['baseline','before','after','reader','work','raw']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--calls',type=Path)
    p.add_argument('--arguments',type=Path)
    p.add_argument('--option',choices=['A','B','C'],default='C')
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--batch-size',type=int,default=256)
    p.add_argument('--resume-existing',action='store_true',help='Parse retained variant inputs before reusing completed extraction')
    p.add_argument('--previous-units',type=Path,help='Deduplicate exact existing before/option inputs on node disk')
    a=p.parse_args();work=a.work.resolve();raw=a.raw.resolve()
    if a.jobs<1 or a.batch_size<1:p.error('jobs and batch size must be positive')
    if work.is_relative_to('/workspaces'):p.error('compiler scratch must be on node disk')
    work.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True)
    attempt=str(time.time_ns());attempt_raw=raw/attempt;attempt_raw.mkdir()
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
        records={}
        for manifest in folder.glob('functions-*.tsv'):
            with manifest.open()as stream:
                for row in csv.DictReader(stream,delimiter='\t'):
                    if all(value is not None for value in row.values()):records[row['id']]=row
        if arm=='before':
            source_table=a.baseline/'source-functions.tsv.gz'
            if not source_table.exists():source_table=a.baseline/'functions.tsv.gz'
            with gzip.open(source_table,'rt')as stream:
                records.update({row['id']:row for row in csv.DictReader(stream,delimiter='\t')})
        reusable=set()
        if a.resume_existing and arm!='before':
            def valid(name):
                index=str(by[name]['id']);target=folder/(index+'.bc')
                if not target.is_file()or index not in records:return None
                q=subprocess.run(['llvm-dis-18',str(target),'-o','/dev/null'],capture_output=True)
                if q.returncode:
                    bad=attempt_raw/'incomplete-inputs';bad.mkdir(exist_ok=True)
                    (bad/(index+'.bc.gz')).write_bytes(gzip.compress(target.read_bytes(),mtime=0))
                    (bad/(index+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=q.args,
                        returncode=q.returncode,stderr=q.stderr.decode(errors='replace'))).encode(),mtime=0))
                return index if not q.returncode else None
            with ThreadPoolExecutor(max_workers=a.jobs)as pool:
                reusable={index for index in pool.map(valid,sorted(selected))if index is not None}
        missing=[]
        for name in sorted(selected):
            index=str(by[name]['id']);receipt=a.baseline/'rows'/(index+'.json.gz')
            target=folder/(index+'.bc')
            if index in reusable:continue
            if arm=='before'and receipt.is_file():
                row=json.load(gzip.open(receipt,'rt'));digest=row['input_ir_hash']
                blob=a.baseline.parent/'wk-cache/blobs'/digest[:2]/(digest+'.gz')
                if row['function']!=name:raise ValueError('baseline name mismatch')
                previous=a.previous_units/arm/(index+'.bc')if a.previous_units else None
                if previous and previous.is_file()and hashlib.file_digest(previous.open('rb'),'sha256').hexdigest()==digest:
                    if target.exists()and hashlib.file_digest(target.open('rb'),'sha256').hexdigest()!=digest:
                        bad=attempt_raw/'regrown-before-inputs';bad.mkdir(exist_ok=True)
                        data=target.read_bytes();(bad/(index+'.bc.gz')).write_bytes(gzip.compress(data,mtime=0))
                        (bad/(index+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
                            expected_SHA256=digest,regrown_SHA256=hashlib.sha256(data).hexdigest(),
                            restored_from=str(previous))).encode(),mtime=0))
                        target.unlink()
                    if not target.exists():os.link(previous,target)
                    cached.append(dict(id=index,SHA256=digest,origin=str(previous)));continue
                if target.is_file()and hashlib.file_digest(target.open('rb'),'sha256').hexdigest()==digest:
                    cached.append(dict(id=index,SHA256=digest,origin='existing matched input'));continue
                if blob.is_file():
                    data=gzip.decompress(blob.read_bytes())
                    if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('baseline input blob mismatch')
                    target.write_bytes(data);cached.append(dict(id=index,SHA256=digest,origin=str(blob)));continue
            missing.append(index)
        if not missing:continue
        batches=[missing[n:n+a.batch_size]for n in range(0,len(missing),a.batch_size)]
        def extract(number):
            part=work/(arm+'-parts')/attempt/str(number);part.mkdir(parents=True,exist_ok=True)
            argv=[str(a.reader.resolve()),'--input',str(path.resolve()),'--out',str(part),
                  '--select='+','.join(batches[number])]
            q=subprocess.run(argv,capture_output=True)
            (attempt_raw/(arm+'-batch-'+str(number)+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,returncode=q.returncode,
                stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace'))).encode(),mtime=0));q.check_returncode()
            manifest=part/'functions-0.tsv'
            with manifest.open()as stream:rows=list(csv.DictReader(stream,delimiter='\t'))
            for row in rows:
                unit=part/(row['id']+'.bc');target=folder/(row['id']+'.bc')
                previous=a.previous_units/arm/unit.name if a.previous_units else None
                if previous and previous.is_file()and unit.read_bytes()==previous.read_bytes():
                    target.unlink(missing_ok=True);os.link(previous,target);unit.unlink()
                else:shutil.move(str(unit),target)
            return rows
        with ThreadPoolExecutor(max_workers=a.jobs)as pool:
            for rows in pool.map(extract,range(len(batches))):records.update({row['id']:row for row in rows})
        with(folder/'functions-0.tsv').open('w')as stream:
            rows=[records[str(by[name]['id'])]for name in sorted(selected)]
            writer=csv.DictWriter(stream,list(rows[0]),delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(rows)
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
