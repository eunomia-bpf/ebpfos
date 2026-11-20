"""Inspect A/B before preparation, retaining previously uncompiled originals.

This candidate census supplies no admission gains. The ordinary compiler,
linker and verifier must still check generated variants under one recipe.
"""
import argparse
from collections import Counter
from tools.common import write_csv_stream
import gzip
import json
from pathlib import Path
import subprocess


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['config','source','tool','work','raw','report']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--mode',choices=['A','B'],required=True);p.add_argument('--read-saved',action='store_true')
    p.add_argument('--prepared',action='store_true',help='Allow generated helper definitions in prepared input')
    a=p.parse_args();config=json.loads(a.config.read_text());work=a.work.resolve();raw=a.raw.resolve();mode=a.mode
    work.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True);a.report.mkdir(parents=True,exist_ok=True)
    saved=raw/(mode+'-source.jsonl.gz')
    if not a.read_saved:
        argv=[str(a.tool.resolve()),'--image',str(Path(config['image_btf']).resolve()),str(a.source.resolve()),mode,str(work/(mode+'-source.bc'))]
        q=subprocess.run(argv,capture_output=True)
        saved.write_bytes(gzip.compress(q.stdout,mtime=0))
        (raw/(mode+'-source.command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,returncode=q.returncode,
            stderr=q.stderr.decode(errors='replace'))).encode(),mtime=0));q.check_returncode()
    rows=[json.loads(line)for line in gzip.open(saved,'rt')]
    baseline={}
    classification=Path(config['classification_rows'])if config.get('classification_rows')else Path(config['source_run'])/'per-function.jsonl.gz'
    with gzip.open(classification,'rt')as stream:
        for line in stream:
            r=json.loads(line);baseline[r['function']]={k:r[k]for k in ['id','compiled','compiler_stage']}
    all_rows=rows
    if a.prepared:rows=[row for row in rows if row['function']in baseline]
    compact=[]
    for row in rows:
        known=baseline.get(row['function'],dict(id=None,compiled=None,compiler_stage='unrecorded'))
        compact.append(dict(**known,function=row['function'],status=row['status'],
            candidate_arguments=row.get(mode+'_candidates',0),changed_arguments=row.get('changed_arguments',0)))
    compact.sort(key=lambda r:(r['id'] is None,int(r['id']) if r['id'] is not None else 0))
    columns=['id','compiled','compiler_stage','function','status','candidate_arguments','changed_arguments']
    for offset in range(0,len(compact),4000):
        with(a.report/f'{mode}-source-arguments-{offset//4000:02d}.csv').open('w')as stream:
            write_csv_stream(stream, compact[offset:offset+4000], columns)
    summary=dict(option=mode,originals=sum(r['function'] in baseline for r in compact),
        observed_rows=len(rows),unobserved_originals=len(set(baseline)-{r['function'] for r in compact}),
        unclassified_rows=sum(r['compiled'] is None for r in compact),
        compiled_originals=sum(r['compiled'] is True for r in compact),
        candidate_functions=sum(bool(r['candidate_arguments'])for r in compact),
        candidate_compiled_functions=sum(bool(r['candidate_arguments']) and r['compiled'] is True for r in compact),
        candidate_uncompiled_stages=dict(Counter(r['compiler_stage']for r in compact if r['candidate_arguments']and r['compiled'] is False)),
        auxiliary_functions=len(all_rows)-len(rows),
        statuses=dict(Counter(r['status']for r in compact)),
        admission_gain_measured=False,default_pipeline_changed=False,new_KVM_runs=0)
    (raw/(mode+'-source-summary.json.gz')).write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0));print(json.dumps(summary),flush=True)
