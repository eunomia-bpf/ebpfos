"""Drain completed scope objects while the whole-image preparation continues.

Each finite selection is saved before loading, so restarting resumes that
selection through the existing verdict cache. Final whole-image comparison
remains the responsibility of scope_measure; no gain or tier is inferred here.
"""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import time

from scope_ready import ready_objects
from scope_interval import packed as write_packed


from tools.eval.cli import command as evaluation_command

def packed(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix('.tmp')
    write_packed(temporary, value, parents=False)
    temporary.replace(path)


def identifiers(path):
    with gzip.open(path,'rt')as stream:return {int(json.loads(line)['id'])for line in stream}


def publish(option,raw,batch,saved):
    outcomes=saved/'functions.jsonl.gz'
    with gzip.open(outcomes,'rt')as stream:rows=[json.loads(line)for line in stream]
    summary=json.load(gzip.open(saved/'summary.json.gz','rt'))
    classes=Counter((r.get('load_verifier_class')or r.get('load_verification')or r['verification'],
        r.get('own_body_verdict','not_checked'))for r in rows if r.get('rc')!=0)
    with(batch/'failures.csv').open('w')as stream:
        writer=csv.writer(stream,lineterminator='\n');writer.writerow(['rank','load_failure_class','own_body_verdict','programs','whole_image'])
        writer.writerows((rank,*key,count,False)for rank,(key,count)in enumerate(classes.most_common(),1))
    (batch/'analysis.md').write_text(
        f"This finite {option} batch completes {summary['programs']} prepared roots: "
        f"{summary['own_body_admitted']} own-body admissions and {summary['complete_loads']} complete loads, "
        f"with {summary['verification']['reused']} exact verdicts reused and "
        f"{summary['verification']['fresh_verdicts']} fresh KVM records "
        f"([results CSV](results.csv), [functions CSV](functions.csv), [load failures](failures.csv)). "
        f"The saved selection, command, complete per-root records and worker output are under `{saved}`; "
        f"raw guest logs remain under `{raw/'kvm'}`. These load checks execute no source function. "
        "This is not a whole-image gain, landing order or final tier; scope_measure joins all affected outcomes with the completed baseline.\n")
    return rows,summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['raw','work','source','report','build','kernel-build']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--option',choices=list('ABC'),required=True)
    p.add_argument('--module',type=Path)
    p.add_argument('--exclude',type=Path,action='append',default=[])
    p.add_argument('--after',type=Path,action='append',default=[],help='Wait for an existing finite worker receipt')
    p.add_argument('--limit',type=int,default=128)
    p.add_argument('--minimum-ready',type=int,default=1,
        help='Accumulate this many new ready roots before starting a batch; saved selections always resume')
    p.add_argument('--max-batches',type=int,help='Stop after this many completed batches (diagnostics)')
    a=p.parse_args();raw=a.raw.resolve();work=a.work.resolve();report=a.report.resolve()
    if work.is_relative_to('/workspaces'):p.error('scratch belongs on node disk')
    if a.limit<1 or(a.max_batches is not None and a.max_batches<1):p.error('batch sizes must be positive')
    if not 1<=a.minimum_ready<=a.limit:p.error('--minimum-ready must be between 1 and --limit')
    state=raw/'ready-verification'/report.name/'follow.json.gz'
    config=dict(option=a.option,raw=str(raw),source=str(a.source.resolve()),
        report=str(report),limit=a.limit,minimum_ready=a.minimum_ready,after=list(map(str,a.after)),exclude=list(map(str,a.exclude)),
        whole_image_admission_gain_measured=False)
    for receipt in a.after:
        while True:
            try:previous=json.load(gzip.open(receipt,'rt'))
            except(FileNotFoundError,EOFError,json.JSONDecodeError):previous={}
            if previous.get('state')=='failed':raise RuntimeError('preceding worker failed: '+str(receipt))
            if previous.get('state')=='complete':break
            packed(state,dict(config,state='waiting for preceding batch',receipt=str(receipt)))
            time.sleep(30)
    report.mkdir(parents=True,exist_ok=True)
    (report/'config.json').write_text(json.dumps(config,indent=2)+'\n')
    done=set().union(*(identifiers(path)for path in a.exclude));number=0
    while True:
        label=report.name+f'-{number:04d}'
        batch=report/label;saved=raw/'ready-verification'/label
        selection=saved/'selection.jsonl.gz';outcomes=saved/'functions.jsonl.gz'
        if outcomes.exists():
            rows,summary=publish(a.option,raw,batch,saved)
            done.update(r['id']for r in rows);number+=1
            if a.max_batches and number>=a.max_batches:break
            continue
        # Resume an interrupted selection even if the full run has since
        # finished. Completed verdict keys make this an exact readback.
        if not selection.exists():
            if(raw/'measurement.json.gz').exists():break
            selected=ready_objects(raw/'load-objects',done,a.limit)
            if len(selected)<a.minimum_ready:
                packed(state,dict(config,state='waiting for prepared objects',batches=number,ready_programs=len(selected)))
                time.sleep(30);continue
            saved.mkdir(parents=True,exist_ok=True)
            temporary=selection.with_suffix('.tmp')
            temporary.write_bytes(gzip.compress((''.join(json.dumps(dict(id=i))+'\n'for i in selected)).encode(),mtime=0))
            temporary.replace(selection)
        command=[*evaluation_command(str(Path(__file__).with_name('scope_ready.py')))]
        for name,value in [('raw',raw),('work',work/label),('source',a.source),
                ('report',batch),('build',a.build),('kernel-build',a.kernel_build),('selection',selection)]:
            command+=['--'+name,str(value)]
        if a.module:command+=['--module',str(a.module)]
        batch.mkdir(parents=True,exist_ok=True)
        (batch/'config.json').write_text(json.dumps(dict(config,command=command,selection=str(selection)),indent=2)+'\n')
        packed(state,dict(config,state='loading',batches=number,selection=str(selection),command=command))
        with(saved/'worker.log').open('ab',buffering=0)as log:
            result=subprocess.run(command,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:
            packed(state,dict(config,state='failed',batches=number,returncode=result.returncode))
            raise RuntimeError('finite scope loader failed; retained selection: '+str(selection))
        rows,summary=publish(a.option,raw,batch,saved)
        done.update(r['id']for r in rows);number+=1
        packed(state,dict(config,state='batch complete',batches=number,programs=len(done)))
        print(json.dumps(dict(batch=label,**summary)),flush=True)
        if a.max_batches and number>=a.max_batches:break
    packed(state,dict(config,state='complete',batches=number,programs=len(done)))
