#!/usr/bin/env python3
"""One three-arm scoped module-cut experiment, using the existing WK compiler."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
MODULES=[('8250','drivers/tty/serial/8250'),('tracefs','fs/tracefs'),('pidfs','fs/pidfs.c')]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from publication import submit


def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def packed(path,data):path.write_bytes(gzip.compress(json.dumps(data,sort_keys=True).encode(),mtime=0))
def table(path,fields,rows):
    with path.open('w') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
    if path.stat().st_size>1_000_000:raise ValueError('extract exceeds 1 MB')


def mechanism(cause):
    lower=cause.lower()
    if 'indirect' in lower or 'function address' in lower:
        return 'checked indirect dispatch','SC','check actual callback/ops target BTF and native C ABI at the open boundary; preserve source receiver types'
    if 'or_null' in lower or 'non-null' in lower or 'nonnull' in lower:
        return 'NULL checks','V','retain original source NULL guards and nullable pointer transport; no invented guard'
    if any(s in lower for s in ['abi','prototype','native binding','native-boundary','argument register','stack arguments']):
        if 'write authority' not in lower:
            return 'ABI adapters','P / V','match the actual native prototype and retained source arguments; preserve contracts'
    if any(s in lower for s in ['loop','jump','limit','stack']):
        return 'source-bounded iteration','U','prove original iteration progress or preserve resumable source state; never raise verifier budgets'
    if any(s in lower for s in ['pointer','scalar','trusted','authority','ownership','global','unresolved extern']):
        return 'typed globals / checked argument transport','U / V','preserve typed Linux objects, field ownership, stored-value type and source lifetime'
    if 'assembly' in lower:
        return 'hardware leaf boundary / ABI adapters','P / SC','use the smallest declared hardware primitive; keep surrounding driver logic eBPF'
    return 'needs diagnostic triage','WK','inspect the exact retained compiler/verifier stop before claiming a mechanism fixes it'


def publish(args,completed):
    raw=args.raw;out=args.output;out.mkdir(parents=True,exist_ok=True)
    with (ROOT/'experiments/wk-module-cut/members.csv').open() as f:members=list(csv.DictReader(f))
    counts=[];functions=[];groups=[];objects=[]
    spec=importlib.util.spec_from_file_location('cut_audit',ROOT/'experiments/wk-busybox-open/publish_scoped.py')
    audit_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit_module)
    for label,module in MODULES:
        selected={x['function'] for x in members if x['module']==module}
        arm=raw/label
        if label not in completed:
            counts.append(dict(module=module,functions=len(selected),compiled='pending',own_body_admitted='pending',closure_complete='pending',loads='pending'))
            continue
        result=read(arm/'result.json.gz');audit=read(arm/'audit.json.gz')
        with gzip.open(arm/'per-function.jsonl.gz','rt') as stream:all_rows=[json.loads(line) for line in stream]
        audit_module.refresh_verifier_causes(arm,all_rows)
        by_name={row['function']:row for row in all_rows}
        rows=[by_name[row['function']] for row in result['root_rows']]
        for row in rows:row['normalized_cause']=None if row['admitted'] else audit_module.cause(row)
        assert sum(row['compiled'] for row in rows)==result['compiled']
        assert sum(row['admitted'] for row in rows)==result['admitted']
        assert {x['function'] for x in rows}==selected and len(rows)==len(selected)
        assert audit['complete_triplets']==result['ready'] and audit['own_body_evidence_matches']
        counts.append(dict(module=module,functions=len(selected),compiled=result['compiled'],own_body_admitted=result['admitted'],closure_complete=result['closure_complete'],loads=result['ready']))
        if result['ready']:
            checked=audit_module.physical_object_readback(arm,all_rows)
            packed(arm/'physical-object-audit.json.gz',dict(objects=checked,compiler_calls=0,kvm_calls=0))
            for record in checked:objects.append(dict(module=module,**record))
        causes=Counter()
        for row in rows:
            cause='admitted' if row['admitted'] else row['normalized_cause']
            fix,owner,obligation=mechanism(cause) if cause!='admitted' else ('','','')
            functions.append(dict(module=module,function=row['function'],compiled=row['compiled'],own_body_admitted=row['admitted'],closure_complete=row['closure_complete'],own_body_verdict=row.get('own_body_verdict'),cause=cause,instruction=row.get('verifier_instruction'),failed_subprogram=row.get('failed_subprogram'),mechanism=fix,owner=owner,remaining_obligation=obligation))
            causes[cause]+=1
        for mandatory in ['dependency not compiled','assembly: inline asm','codegen: unimplemented opcode']:
            if not any(('assembly' in c if 'assembly' in mandatory else mandatory in c) for c in causes):causes[mandatory]=0
        for cause,count in sorted(causes.items(),key=lambda x:(-x[1],x[0])):
            fix,owner,obligation=mechanism(cause) if cause!='admitted' else ('','','')
            groups.append(dict(module=module,cause=cause,functions=count,mechanism=fix,owner=owner,remaining_obligation=obligation))
    table(out/'counts.csv',list(counts[0]),counts)
    if functions:table(out/'functions.csv',list(functions[0]),functions)
    if groups:table(out/'failure-classes.csv',list(groups[0]),groups)
    table(out/'object-audit.csv',list(objects[0]) if objects else ['module','id','function','object_sha256','protocol_sha256','verdict_cache_key','verdict_cached'],objects)
    setup=read(raw/'launch.json.gz');registry=read(raw/'registry.json.gz')
    lines=['# Three complete module cuts','',
        'Default target: **8250**. The comparison keeps every original function in each selected module as eBPF and prohibits original outside functions, outside-source specializations and unattributed generated bodies from becoming BPF support. Outside calls must cross the actual registered native boundary. Real compiled internal callee bodies are global subprograms; an unavailable internal body remains a dependency refusal. No placeholders or native-body admission credit.','',
        '| Module | Original functions | Compiled | Own body admitted | Internal closure | KVM loads |','|---|---:|---:|---:|---:|---:|']
    for row in counts:lines.append('| '+ ' | '.join(str(row[k]) for k in ['module','functions','compiled','own_body_admitted','closure_complete','loads'])+' |')
    lines += ['', '[Every function](functions.csv), [cause-first mechanisms/owners](failure-classes.csv), [counts](counts.csv) and [physical load receipts](object-audit.csv) retain the scoped measurements. Mechanisms identify the next source obligation, not a promise that one rule supplies full admission. NULL checks must reflect Linux source; iteration work preserves source semantics and unchanged verifier budgets.','',
        f"Compiler `{setup['revision']}`; image `{registry['image_sha256']}`. The registration-only extension booted in real KVM: **5,700 IDs in ten successful groups**, including 61 additional original native APIs; `bcmp` retains its already registered flags. Four CPUs/4,096 MiB, matching configuration and unchanged limits. Native BTF/prototypes, trust/lifetime/field obligations and existing KOperations remain. No entry is attached or executed by these admission loads.", '',
        f"Raw: `{raw.relative_to(ROOT)}/`; each module's `result.json.gz`, `audit.json.gz`, compressed per-function table, compiler diagnostics and KVM triplets remain under its labelled subdirectory. Bootstrap: `registry.json.gz` / `registry.serial.log.gz`; real native-body selection: `native-boundary.json.gz`. [Complete member selection](../../../../experiments/wk-module-cut/members.csv). No new whole-image batch; existing full/scoped controllers remain independent.", '',
        'Status: '+ ('all three module cuts completed; choose target from the measured failure classes.' if len(completed)==3 else 'partial scoped experiment; remaining module verdicts are pending. No target switch yet.')]
    (out/'analysis.md').write_text('\n'.join(lines)+'\n')
    selected=[str(p.relative_to(ROOT)) for p in out.glob('*') if p.is_file()]
    submit(ROOT,selected)
    print('published or queued scoped module checkpoint',len(completed),flush=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--raw',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--revision',required=True);ap.add_argument('--inventory-reader',type=Path,required=True);a=ap.parse_args()
    state=json.loads((ROOT/'.build/wk-whole-kernel/module-cut-current.json').read_text())
    image=a.build/'image';definition=Path(state['definition']);metadata=a.raw/'candidate-definition.json.gz';complete=[]
    controller=a.build.parent/(a.raw.name+'-scoped.py')
    if not controller.exists():controller.write_bytes((ROOT/'experiments/wk-busybox-open/scoped.py').read_bytes())
    (a.raw/'scoped.py.gz').write_bytes(gzip.compress(controller.read_bytes(),mtime=0))
    packed(a.raw/'launch.json.gz',dict(revision=a.revision,image=str(image),native_set=str(definition),guest_cpus=4,guest_memory_mb=4096,scope='one three-module scoped experiment; no new whole-image batch',entries_executed=False))
    for label,module in MODULES:
        arm=a.raw/label;work=a.build/label;arm.mkdir(exist_ok=True);work.mkdir(exist_ok=True)
        if not (arm/'result.json.gz').exists():
            argv=[sys.executable,'-P',str(controller),'--build',str(work),'--raw',str(arm),'--kernel-build',str(image),'--native-set',str(definition),'--definition-json',str(metadata),'--revision',a.revision,'--jobs','2','--load-jobs','4','--inventory-reader',str(a.inventory_reader),'--module-members',str(ROOT/'experiments/wk-module-cut/members.csv'),'--module-name',module,'--original-inventory','/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv','--module-source-reader',str(a.build/'source-reader')]
            packed(arm/'command.json.gz',dict(argv=argv))
            with (work/'controller.log').open('ab') as log:p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
            packed(arm/'process.json.gz',dict(pid=p.pid,argv=argv));rc=p.wait()
            if rc:
                packed(arm/'controller-failure.json.gz',dict(rc=rc,log=str(work/'controller.log')))
                raise RuntimeError(module+' controller failed; retained diagnostics: '+str(work/'controller.log'))
        complete.append(label);publish(a,complete)
if __name__=='__main__':main()
