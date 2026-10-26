#!/usr/bin/env python3
"""Verify finished scope load objects while their preparation continues.

These are completed partial loads, not a whole-image admission comparison.
The final scope measurement reuses their exact existing offline verdict keys.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import sys
import time

CODE=Path(__file__).resolve().parent
sys.path.insert(0,str(CODE))
import run as runner
from scope_load import verify
from subprograms import configure_names,collect_evidence


def ready_objects(directory,excluded=(),limit=None,requested=None):
    selected=[]
    candidates=([directory/f'{index}.o.gz'for index in requested]if requested is not None else
        sorted(directory.glob('*.o.gz'),key=lambda path:int(path.name.split('.')[0])))
    for path in candidates:
        index=int(path.name.split('.')[0])
        if index in excluded:continue
        try:
            with gzip.open(path,'rb')as stream:
                while stream.read(1<<20):pass
        except(EOFError,OSError):continue # A preparation writer may still be packing it.
        selected.append(index)
        if requested is None and limit is not None and len(selected)>=limit:break
    return selected


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['raw','work','source','report','build','kernel-build']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--module',type=Path)
    p.add_argument('--limit',type=int,default=128)
    p.add_argument('--guest-jobs',type=int,default=1)
    p.add_argument('--exclude',type=Path,action='append',default=[],help='Completed earlier ready-object function records')
    p.add_argument('--selection',type=Path,help='Repeat the exact IDs from completed ready-object function records')
    a=p.parse_args();raw=a.raw.resolve();work=a.work.resolve();source=a.source.resolve()
    if work.is_relative_to('/workspaces'):p.error('scratch belongs on node disk')
    work.mkdir(parents=True,exist_ok=True);a.report.mkdir(parents=True,exist_ok=True)
    identity=json.load(gzip.open(raw/'identity.json.gz','rt'))
    runner.KERNEL_BUILD=a.kernel_build.resolve()
    if runner.digest(runner.KERNEL_BUILD/'arch/x86/boot/bzImage')!=identity['image']['image.bzImage']:
        raise ValueError('measurement image changed')
    build=a.build.resolve()
    if runner.digest(build/'loader')!=identity['compiler']['loader']:raise ValueError('loader changed')
    with gzip.open(source/'function-debug-names.tsv.gz','rt')as stream:
        configure_names(list(csv.reader(stream,delimiter='\t')))
    with gzip.open(source/'compilation-only.jsonl.gz','rt')as stream:
        baseline={int(r['id']):r for line in stream if(r:=json.loads(line))}
    excluded=set()
    for path in a.exclude:
        with gzip.open(path,'rt')as stream:excluded.update(int(json.loads(line)['id'])for line in stream)
    requested=None
    if a.selection:
        with gzip.open(a.selection,'rt')as stream:requested=[int(json.loads(line)['id'])for line in stream]
    selection=ready_objects(raw/'load-objects',excluded,a.limit,requested)
    if requested is not None and selection!=[i for i in requested if i not in excluded]:
        raise RuntimeError('saved selection has missing or incomplete load objects')
    rows={i:dict(id=i,function=baseline[i]['function'],compiled=True,verification='ready',admitted=False)for i in selection}
    destination=raw/'ready-verification'/a.report.name;destination.mkdir(parents=True,exist_ok=True)
    temporary=destination/'selection.tmp'
    temporary.write_bytes(gzip.compress(
        (''.join(json.dumps(dict(id=i,function=baseline[i]['function']))+'\n'for i in selection)).encode(),mtime=0))
    temporary.replace(destination/'selection.jsonl.gz')
    print('ready scope objects',len(selection),flush=True)
    measured=verify(build,raw,selection,rows,work,a.module,a.guest_jobs)
    collect_evidence(list(rows.values()))
    fields=['id','function','compiled','verification','admitted','own_body_verdict','verdict_cached']
    with(a.report/'functions.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fields,extrasaction='ignore',lineterminator='\n');writer.writeheader();writer.writerows(rows.values())
    summary=dict(programs=len(rows),own_body_admitted=sum(r.get('own_body_verdict')=='admitted'for r in rows.values()),
        complete_loads=sum(r.get('rc')==0 for r in rows.values()),verification=measured,
        whole_image_admission_gain_measured=False,recorded_at=time.time())
    (a.report/'results.csv').write_text('programs,own_body_admitted,complete_loads,reused,fresh_verdicts,whole_image_admission_gain_measured\n'+
        f"{len(rows)},{summary['own_body_admitted']},{summary['complete_loads']},{measured['reused']},{measured['fresh_verdicts']},False\n")
    (destination/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
    (destination/'functions.jsonl.gz').write_bytes(gzip.compress((''.join(json.dumps(r)+'\n'for r in rows.values())).encode(),mtime=0))
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
