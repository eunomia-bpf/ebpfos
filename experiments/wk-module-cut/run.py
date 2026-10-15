#!/usr/bin/env python3
"""Scoped whole-subsystem module cuts using the existing WK compiler."""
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
MODULES=[('sched','kernel/sched'),('vfs','fs/*.c')]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from publication import submit
from module_readiness import table_parts


def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def packed(path,data):path.write_bytes(gzip.compress(json.dumps(data,sort_keys=True).encode(),mtime=0))
def table(path,fields,rows):
    with path.open('w') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
    if path.stat().st_size>1_000_000:raise ValueError('extract exceeds 1 MB')


def mechanism(cause):
    lower=cause.lower()
    if 'switch_to' in lower or 'context-switch' in lower:
        return 'native context-switch assembly','P / SC','register the smallest original assembly primitive with its actual ABI; keep scheduler logic eBPF'
    if 'indirect' in lower or 'function address' in lower:
        return 'checked indirect dispatch','SC','check actual callback/ops target BTF and native C ABI at the open boundary; preserve source receiver types'
    if any(s in lower for s in ['or_null','non-null','nonnull','possibly null','null-check']):
        return 'NULL checks','V','preserve source guards and nullable transport; require an explicit checked failure path at an unproved dereference'
    if lower.startswith('dependency not compiled'):
        return 'callee repair (see blocking-callees.csv)','P / U / V / SC','compile the real internal callee and satisfy its own class mechanism; no placeholders'
    if 'unavailable checked binding' in lower:
        return 'checked native boundary / ABI adapters','P / SC','provide the original native body, prototype and lifetime contract before using it at the cut'
    if any(s in lower for s in ['abi','prototype','native binding','native-boundary','argument register','stack arguments']):
        if 'write authority' not in lower:
            return 'ABI adapters','P / V','match the actual native prototype and retained source arguments; preserve contracts'
    if 'stack' in lower and not any(s in lower for s in ['loop','jump']):
        return 'ABI adapters / typed private frames','U / P','preserve original local state across checked frame interfaces within unchanged stack limits'
    if any(s in lower for s in ['loop','jump','limit']):
        return 'source-bounded iteration','U','prove original iteration progress or preserve resumable source state; never raise verifier budgets'
    if any(s in lower for s in ['pointer','scalar','trusted','authority','ownership','global','unresolved extern']):
        return 'typed globals / checked argument transport','U / V','preserve typed Linux objects, field ownership, stored-value type and source lifetime'
    if 'assembly' in lower:
        return 'hardware leaf boundary / ABI adapters','P / SC','use the smallest declared hardware primitive; keep surrounding driver logic eBPF'
    return 'needs diagnostic triage','WK','inspect the exact retained compiler/verifier stop before claiming a mechanism fixes it'


def publish(args,completed):
    raw=args.raw;out=args.output;out.mkdir(parents=True,exist_ok=True)
    with args.members.open() as f:members=list(csv.DictReader(f))
    counts=[];functions=[];groups=[];objects=[];blockers=[];cut_audits=[]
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
        for row in rows:row['normalized_cause']=None if row['admitted'] else audit_module.body_cause(row)
        assert sum(row['compiled'] for row in rows)==result['compiled']
        assert sum(row['admitted'] for row in rows)==result['admitted']
        assert {x['function'] for x in rows}==selected and len(rows)==len(selected)
        assert audit['complete_triplets']==result['ready'] and audit['own_body_evidence_matches']
        outside=set(read(arm/'module-source-ownership.json.gz')['outside_or_unattributed'])
        with Path('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv').open() as stream:
            outside.update(r['function'] for r in csv.DictReader(stream,delimiter='\t') if r['function'] not in selected)
        illegal=[r['function'] for r in all_rows if r['compiled'] and not r.get('native_entry') and r['function'] in outside]
        if illegal:raise ValueError('outside original body compiled inside strict cut: '+str(illegal))
        from hub_checks import global_bodies
        from subprograms import source_name
        inspected=0
        for obj in (arm/'load-objects').glob('*.o.gz'):
            definitions={source_name(n) for n in global_bodies(gzip.decompress(obj.read_bytes()))}
            if forbidden:=definitions&outside:raise ValueError('loaded outside original BPF bodies: '+str(sorted(forbidden)))
            inspected+=1
        cut_receipt=arm/'module-cut-audit.json.gz'
        if (arm/'load-objects').exists():
            if inspected!=result['ready']:raise ValueError('strict cut requires every actual load object')
            cut_result=dict(module=module,objects_inspected=inspected,compiled_outside_original_bodies=0,loaded_outside_original_bodies=0)
            packed(cut_receipt,cut_result)
        elif not result['ready']:
            cut_result=dict(module=module,objects_inspected=0,compiled_outside_original_bodies=0,loaded_outside_original_bodies=0)
            packed(cut_receipt,cut_result)
        else:
            cut_result=read(cut_receipt)
            if cut_result['objects_inspected']!=result['ready']:raise ValueError('retired cut receipt has incomplete prior readback')
        cut_audits.append(cut_result)
        blocked=Counter(callee for row in rows for callee in set(row.get('blocking_callees',[])))
        for callee,n in sorted(blocked.items(),key=lambda x:(-x[1],x[0])):
            target=by_name.get(callee);reason=audit_module.body_cause(target) if target and not target.get('native_entry') else 'unavailable checked binding'
            fix,owner,obligation=mechanism(reason+' '+callee)
            blockers.append(dict(module=module,callee=callee,functions_blocked=n,compiled=bool(target and target['compiled']),cause=reason,mechanism=fix,owner=owner))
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
            verdicts=Counter(row.get('own_body_verdict','not_checked') for row in rows if ('admitted' if row['admitted'] else row['normalized_cause'])==cause)
            groups.append(dict(module=module,cause=cause,functions=count,verdict_scope=json.dumps(dict(verdicts),sort_keys=True),mechanism=fix,owner=owner,remaining_obligation=obligation))
    table(out/'counts.csv',list(counts[0]),counts)
    if functions:table_parts(out,'functions',functions)
    if groups:table(out/'failure-classes.csv',list(groups[0]),groups)
    table(out/'blocking-callees.csv',list(blockers[0]) if blockers else ['module','callee','functions_blocked','compiled','cause','mechanism','owner'],blockers)
    table(out/'module-cut-audit.csv',list(cut_audits[0]) if cut_audits else ['module','objects_inspected','compiled_outside_original_bodies','loaded_outside_original_bodies'],cut_audits)
    table(out/'object-audit.csv',list(objects[0]) if objects else ['module','id','function','object_sha256','protocol_sha256','verdict_cache_key','verdict_cached'],objects)
    setup=read(raw/'launch.json.gz');registry=read(raw/'registry.json.gz')
    lines=['# Whole-subsystem module cuts','',
        'Target: **the entire scheduler (`kernel/sched`)**. VFS core is the optional next arm. The comparison keeps every original function in each selected module as eBPF and prohibits original outside functions, outside-source specializations and unattributed generated bodies from becoming BPF support. Outside calls must cross the actual registered native boundary. Real compiled internal callee bodies are global subprograms; an unavailable internal body remains a dependency refusal. No placeholders or native-body admission credit.','',
        '| Module | Original functions | Compiled | Own body admitted | Internal closure | KVM loads |','|---|---:|---:|---:|---:|---:|']
    for row in counts:lines.append('| '+ ' | '.join(str(row[k]) for k in ['module','functions','compiled','own_body_admitted','closure_complete','loads'])+' |')
    lines += ['', '[Every function](functions-01.csv) (continued in the numbered CSV parts), [cause-first mechanisms/owners](failure-classes.csv), [counts](counts.csv) and [physical load receipts](object-audit.csv), [strict-cut readback](module-cut-audit.csv) and [overlapping dependency ranking](blocking-callees.csv) retain the scoped measurements. Compiler failures, named body refusals and bodies blocked before checking remain distinct in the verdict-scope breakdown. Mechanisms identify the next source obligation, not a promise that one rule supplies full admission. NULL checks must reflect Linux source; iteration work preserves source semantics and unchanged verifier budgets.','',
        f"Compiler `{setup['revision']}`; image `{registry['image_sha256']}`. The registration-only extension booted in real KVM: **{registry['ids']:,} IDs in {len(registry['groups'])} successful groups**. Existing native flags and contracts are retained. Four CPUs/4,096 MiB, matching configuration and unchanged limits. Native BTF/prototypes, trust/lifetime/field obligations and existing KOperations remain. No entry is attached or executed by these admission loads.", '',
        f"Raw: `{raw.relative_to(ROOT)}/`; each module's `result.json.gz`, `audit.json.gz`, compressed per-function table, compiler diagnostics and KVM triplets remain under its labelled subdirectory. Bootstrap: `registry.json.gz` / `registry.serial.log.gz`; real native-body selection: `native-boundary.json.gz`. [Complete member selection](../../../../experiments/wk-module-cut/large-members.csv). No new whole-image batch; existing full/scoped controllers remain independent.", '',
        'Status: '+ ('all requested subsystem cuts completed; scheduler remains the operator target.' if len(completed)==len(MODULES) else 'partial scoped experiment; remaining subsystem verdicts are pending.')]
    (out/'analysis.md').write_text('\n'.join(lines)+'\n')
    selected=[str(p.relative_to(ROOT)) for p in out.glob('*') if p.is_file()]
    scheduler=next((row for row in counts if row['module']=='kernel/sched'),None)
    if scheduler and scheduler['compiled']!='pending':
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text()
        before=next((line for line in text.splitlines() if line.startswith('Target **kernel/sched')),None)
        if before:
            after=(f"Target **kernel/sched (827 originals)**: **{scheduler['compiled']} compiled / {scheduler['own_body_admitted']} own-body admitted / {scheduler['closure_complete']} closure-complete**; "
                   f"compiler `{setup['revision'][:9]}`, image `{registry['image_sha256'][:12]}`; VFS core ({next((r['functions'] for r in counts if r['module']=='fs/*.c'),1684)}) follows. "
                   f"[Counts/classes/mechanisms](../../{(out/'analysis.md').relative_to(ROOT)}).")
            status.write_text(text.replace(before,after));selected.append(str(status.relative_to(ROOT)))
    submit(ROOT,selected)
    print('published or queued scoped module checkpoint',len(completed),flush=True)


def main():
    ap=argparse.ArgumentParser()
    for name in ['build','raw','output','kernel-build','native-set','definition-json','module-source-reader']:
        ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--revision',required=True)
    ap.add_argument('--inventory-reader',type=Path)
    ap.add_argument('--members',type=Path,default=ROOT/'experiments/wk-module-cut/large-members.csv')
    ap.add_argument('--scheduler-only',action='store_true')
    a=ap.parse_args()
    global MODULES
    if a.scheduler_only:MODULES=MODULES[:1]
    image=a.kernel_build;definition=a.native_set;metadata=a.definition_json;complete=[]
    controller=a.build.parent/(a.raw.name+'-scoped.py')
    if not controller.exists():controller.write_bytes((ROOT/'experiments/wk-busybox-open/scoped.py').read_bytes())
    (a.raw/'scoped.py.gz').write_bytes(gzip.compress(controller.read_bytes(),mtime=0))
    packed(a.raw/'launch.json.gz',dict(revision=a.revision,image=str(image),native_set=str(definition),guest_cpus=4,guest_memory_mb=4096,scope='scheduler module cut; optional VFS core follows; no new whole-image batch',entries_executed=False))
    for label,module in MODULES:
        arm=a.raw/label;work=a.build/label;arm.mkdir(exist_ok=True);work.mkdir(exist_ok=True)
        if not (arm/'result.json.gz').exists():
            active=read(arm/'process.json.gz') if (arm/'process.json.gz').exists() else None
            proc=Path('/proc')/str(active['pid']) if active else None
            if proc and (proc/'cmdline').exists() and str(arm).encode() in (proc/'cmdline').read_bytes():
                print('adopting active module arm',module,active['pid'],flush=True)
                while proc.exists() and (proc/'stat').read_text().split(') ',1)[1].split()[0]!='Z':
                    time.sleep(2)
                if not (arm/'result.json.gz').exists():raise RuntimeError('adopted module arm stopped without completed result: '+module)
            else:
                argv=[sys.executable,'-P',str(controller),'--build',str(work),'--raw',str(arm),'--kernel-build',str(image),'--native-set',str(definition),'--definition-json',str(metadata),'--revision',a.revision,'--jobs','2','--load-jobs','4','--module-members',str(a.members),'--module-name',module,'--original-inventory','/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv','--module-source-reader',str(a.module_source_reader)]
                if a.inventory_reader:argv += ['--inventory-reader',str(a.inventory_reader)]
                packed(arm/'command.json.gz',dict(argv=argv))
                with (work/'controller.log').open('ab') as log:p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
                packed(arm/'process.json.gz',dict(pid=p.pid,argv=argv));rc=p.wait()
                if rc:
                    packed(arm/'controller-failure.json.gz',dict(rc=rc,log=str(work/'controller.log')))
                    raise RuntimeError(module+' controller failed; retained diagnostics: '+str(work/'controller.log'))
        complete.append(label);publish(a,complete)
if __name__=='__main__':main()
