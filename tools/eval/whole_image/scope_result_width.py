#!/usr/bin/env python3
"""Compare native-result normalization and regenerate changed compiled units.

This measures compiler output, without inferring a verifier admission.
"""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['manifest','before','after','codegen','work','raw','report']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.work.resolve().is_relative_to('/workspaces'):p.error('scratch belongs on node disk')
    for directory in [a.work,a.raw,a.report]:directory.mkdir(parents=True,exist_ok=True)
    units={index:(name,Path(path))for line in a.manifest.read_text().splitlines()
           for index,name,path in [line.split('\t')]}
    def read(path):
        with path.open()as stream:return {r['id']:r for r in csv.DictReader(stream)}
    before,after=read(a.before),read(a.after)
    if before.keys()!=units.keys()or after.keys()!=units.keys():raise ValueError('incomplete normalization comparison')
    binary=a.codegen.resolve();rows=[]
    for index,(name,path)in units.items():
        if before[index]['function']!=name or after[index]['function']!=name:raise ValueError('function mismatch')
        changed=before[index]['output_SHA256']!=after[index]['output_SHA256']
        rc=0
        if changed:
            unit=a.work/(index+'.bc');obj=a.work/(index+'.o')
            unit.write_bytes(gzip.decompress(path.read_bytes()))
            argv=[str(binary),'-mtriple=bpf','-mcpu=v4','-filetype=obj',str(unit),'-o',str(obj)]
            q=subprocess.run(argv,capture_output=True);rc=q.returncode
            receipt=dict(argv=argv,returncode=rc,stdout=q.stdout.decode(errors='replace'),
                stderr=q.stderr.decode(errors='replace'),input_SHA256=hashlib.sha256(unit.read_bytes()).hexdigest())
            (a.raw/(index+'.json.gz')).write_bytes(gzip.compress(json.dumps(receipt).encode(),mtime=0))
            if not rc:(a.raw/(index+'.o.gz')).write_bytes(gzip.compress(obj.read_bytes(),mtime=0))
            unit.unlink();obj.unlink(missing_ok=True)
        rows.append(dict(id=index,function=name,before_normalized=int(before[index]['normalized']),
            after_normalized=int(after[index]['normalized']),normalization_changed=changed,
            codegen_executed=changed,codegen_rc=rc,compiled=rc==0,new_KVM_runs=0))
    for start in range(0,len(rows),4000):
        name='functions.csv'if len(rows)<=4000 else f'functions-{start//4000:02d}.csv'
        with(a.report/name).open('w')as stream:
            w=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows[start:start+4000])
    identity=dict(codegen_SHA256=hashlib.sha256(binary.read_bytes()).hexdigest(),
        functions=len(rows),changed=sum(r['normalization_changed']for r in rows),
        compiler_losses=sum(not r['compiled']for r in rows),admission_gain_measured=False)
    (a.raw/'summary.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode(),mtime=0))
    for label,path in [('before.csv.gz',a.before),('after.csv.gz',a.after),('manifest.tsv.gz',a.manifest),('codegen.gz',binary)]:
        (a.raw/label).write_bytes(gzip.compress(path.read_bytes(),mtime=0))
    print(json.dumps(identity),flush=True)


if __name__=='__main__':main()
