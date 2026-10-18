#!/usr/bin/env python3
"""Reparse only published open-image batches; do not run a compiler or guest."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from report import cause,enrich_compiler_failures
from whole_open import class_rows,csv_bytes,verdict_record
from module_readiness import table_parts
from scheduler_kinds import KINDS,kind

ROOT=Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def parts(out,prefix,fields,records):
    if records:table_parts(out,prefix,records)
    else:(out/(prefix+'-01.csv')).write_bytes(csv_bytes(fields,[]))
    return sorted(out.glob(prefix+'-[0-9][0-9].csv'))


def phase_classes(rows):
    """Partition measured first stops before ranking compiler and load causes.

    An open/binding failure of a compiled object is still a load stop, not
    failed code generation or a verifier rejection of its original body.
    """
    result=[]
    for phase,selected in [
        ('compile',[r for r in rows if not r['compiled']]),
        ('compiled load',[r for r in rows if r['compiled'] and not r.get('admitted')]),
    ]:
        groups=class_rows(selected)
        if sum(g['functions'] for g in groups)!=len(selected):
            raise ValueError('first-stop phase partition differs: '+phase)
        result.extend(dict(phase=phase,**g)for g in groups)
    return result


def phase_table(groups,limit=6):
    text='| Phase | Leading first stop | Functions | Owner |\n|---|---|---:|---|\n'
    for phase in ['compile','compiled load']:
        for row in [r for r in groups if r['phase']==phase and r['functions']][:limit]:
            label=row['cause'].replace('|','\\|')
            text+=f"| {phase} | {label} | {row['functions']:,} | {row['owner']} |\n"
    return text


def render(raw):
    raw=raw.resolve()
    published=read(raw/'stream-publication.json.gz')
    number=published['batch']
    out=ROOT/'experiments/wk-whole-kernel/open-image'/raw.name
    rows=[];changed=[];paths=[];positions=0
    for index in range(number+1):
        arm=raw/'batches'/f'{index:04d}'
        audit=read(arm/'audit.json.gz')
        if not audit['own_body_evidence_matches']:
            raise ValueError('published named-body audit disagrees')
        with gzip.open(arm/'per-function.jsonl.gz','rt') as stream:
            batch=[json.loads(line) for line in stream]
        before={r['id']:(r.get('compiled'),r.get('admitted'),r.get('rc'),
                         r.get('own_body_verdict'),cause(r) if not r.get('admitted') else '')
                for r in batch}
        enrich_compiler_failures(raw,batch)
        for row in batch:
            flags=before[row['id']]
            if flags[:4]!=(row.get('compiled'),row.get('admitted'),row.get('rc'),row.get('own_body_verdict')):
                raise ValueError('report reparse changed a measured flag')
            label=cause(row) if not row.get('admitted') else ''
            if label!=flags[4]:
                changed.append(dict(function=row['function'],id=row['id'],
                    previous_cause=flags[4],current_cause=label,
                    recorded_boundary_targets=';'.join(row.get('native_boundary_unavailable',[]))))
            if row.get('own_body_verdict')=='not_checked' and row.get('load_verifier_instruction') is not None:
                positions+=1
        table=out/f'frontier-batch-{index:04d}.csv'
        fields=['id','function','compiled','own_body_verdict','load_rc','cause',
                'instruction','load_instruction','owner']
        table.write_bytes(csv_bytes(fields,[verdict_record(r) for r in batch]))
        paths.append(table);rows.extend(batch)
    counts=dict(total=20965,completed=len(rows),pending=20965-len(rows),
        compiled=sum(bool(r['compiled'])for r in rows),
        own_body_admitted=sum(r.get('own_body_verdict')=='admitted'for r in rows),
        complete_load_admitted=sum(r.get('rc')==0 and r.get('admitted',False)for r in rows),
        corrected_cause_rows=len(changed),unchecked_with_load_instruction=positions,
        compiler_calls=0,kvm_calls=0)
    for key in ['completed','pending','compiled','own_body_admitted','complete_load_admitted']:
        if counts[key]!=published['counts'][key]:raise ValueError('published batch count mismatch: '+key)
    groups=class_rows(rows)
    for group in groups:
        group['verdict_scope']=json.dumps(dict(Counter(r.get('own_body_verdict','not_compiled')
            for r in rows if not r.get('admitted') and cause(r)==group['cause'])),sort_keys=True)
    table=out/'frontier-classes.csv'
    table.write_bytes(csv_bytes(['cause','functions','owner','verdict_scope'],groups));paths.append(table)
    phases=phase_classes(rows)
    table=out/'frontier-phases.csv'
    table.write_bytes(csv_bytes(['phase','cause','functions','owner'],phases));paths.append(table)
    summary=out/'frontier-phases.md'
    summary.write_text(f"**{counts['completed']:,} completed;{counts['compiled']:,} compiled.** "
        "[All phase classes/owners](frontier-phases.csv).\n\n"+phase_table(phases)+
        f"\nRaw:`{raw.relative_to(ROOT)}/batches/NNNN/per-function.jsonl.gz`;"
        "same published first stops,0 compiler/0 KVM calls. Compiled load includes "
        "unchecked open/argument failures;it is not a claim that every original body was verified.\n")
    paths.append(summary)
    targets=defaultdict(set)
    for row in rows:
        for callee in row.get('native_boundary_unavailable',[]):targets[callee].add(row['function'])
    paths+=parts(out,'frontier-native-targets',['callee','measured_roots_refused','owner'],[
        dict(callee=n,measured_roots_refused=len(v),owner='P')
        for n,v in sorted(targets.items(),key=lambda p:(-len(p[1]),p[0]))])
    paths+=parts(out,'frontier-corrections',
        ['function','id','previous_cause','current_cause','recorded_boundary_targets'],changed)
    table=out/'frontier-counts.csv'
    table.write_bytes(csv_bytes(['metric','value'],[dict(metric=k,value=v)for k,v in counts.items()]));paths.append(table)
    with (ROOT/'experiments/wk-module-cut/large-members.csv').open() as stream:
        scheduler={r['function'] for r in csv.DictReader(stream) if r['module']=='kernel/sched'}
    kinds=[]
    for label in [*KINDS,'other image originals']:
        selected=[r for r in rows if (kind(r['function']) if r['function'] in scheduler
                                     else 'other image originals')==label]
        kinds.append(dict(kind=label,measured=len(selected),
            compiled=sum(bool(r['compiled']) for r in selected),
            own_body_admitted=sum(r.get('own_body_verdict')=='admitted' for r in selected),
            complete_load_admitted=sum(r.get('rc')==0 and r.get('admitted',False) for r in selected)))
    table=out/'frontier-kinds.csv'
    table.write_bytes(csv_bytes(list(kinds[0]),kinds));paths.append(table)
    with (ROOT/'experiments/wk-module-cut/large-members.csv').open() as stream:
        vfs={r['function'] for r in csv.DictReader(stream) if r['module']=='fs/*.c'}
    with (ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open() as stream:
        busybox={r['function'] for r in csv.DictReader(stream,delimiter='\t')}
    scopes=[]
    for label,names,total in [('kernel/sched',scheduler,827),('VFS core',vfs,1684),
                              ('BusyBox paths',busybox,1012),('whole image',None,20965)]:
        selected=[r for r in rows if names is None or r['function'] in names]
        scopes.append(dict(scope=label,functions=total,measured=len(selected),
            pending=total-len(selected),compiled=sum(bool(r['compiled']) for r in selected),
            own_body_admitted=sum(r.get('own_body_verdict')=='admitted' for r in selected),
            complete_load_admitted=sum(r.get('rc')==0 and r.get('admitted',False) for r in selected),
            compiled_image_closure='not measured by open-boundary census'))
    table=out/'frontier-scopes.csv'
    table.write_bytes(csv_bytes(list(scopes[0]),scopes));paths.append(table)
    analysis=out/'frontier-analysis.md'
    analysis.write_text(f'''# Published own-body first stops

**{counts['completed']:,} measured /{counts['compiled']:,} compiled /{counts['own_body_admitted']:,} own-body admitted /{counts['complete_load_admitted']:,} complete loads admitted;{counts['pending']:,} pending of20,965.**
[Counts](frontier-counts.csv), [cause-only ranking and owners](frontier-classes.csv).
[Compiler and compiled-load classes/owners](frontier-phases.md) partition the same measured failures;load includes unchecked open/argument failures,not only verifier rejections.
[Scheduler logic, trace-forwarding, generated tracing and initstub counts](frontier-kinds.csv)
are measured membership counts, not gains attributable to a compiler rule; originals outside the scheduler stay separate.
[Module and canonical BusyBox coverage](frontier-scopes.csv) keeps measured and pending functions distinct.
Complete-object admission counts real outlined helpers and checked native imports; it does not establish an all-eBPF closure.
Closure of a compiled image, entry execution and per-call cost are not measured by this open-boundary census.
The real-callee closed cuts remain separate. No placeholder body or verifier-budget change is introduced.

The frozen census reporter misses the newer outside-original scope-guard spelling.
Its earlier successful import pass's empty output, JSON progress or nonterminal inline warnings
replaced {len(changed)} actual post-lowering boundary refusals. The saved structured list of
outside original BPF bodies restores the actual cause; [every correction](frontier-corrections-01.csv), continued in numbered parts.
[Missing checked native targets](frontier-native-targets-01.csv) ranks these observed refusals by
measured roots, not predicted admission gains or a claim that the native callee itself failed compilation.
Dependency-not-compiled, inline assembly and unimplemented opcode remain explicit, including zero rows.

Every `frontier-batch-NNNN.csv` retains the original named body instruction separately from
`load_instruction`. {positions} unchecked bodies have a real load/driver stop position;
those positions are not instructions verified in that body's own code.
All compiled/admitted/whole-load flags are identical to the immutable published batch receipts.
The original `batch-NNNN.csv` and frozen compiler/load artifacts are not rewritten.

Raw: `{raw.relative_to(ROOT)}/batches/NNNN/per-function.jsonl.gz`, each independently replayed
`audit.json.gz`, compiler receipts under `compile/`, and actual KVM archives under each batch's `kvm/`.
`frontier-readback.json.gz` records this reporting projection. This reparse performs0 compiler
and0 KVM calls. Its existing real KVM verdicts were published before this projection.
The [RT offer lists](analysis.md) remain immediately consumable and unchanged.
[Reporting repair and host controls](frontier-reporting-fix.md) retain the initial saved-log comparison.
''')
    paths.append(analysis)
    (raw/'frontier-readback.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        source_publication=published,counts=counts,corrected=changed),sort_keys=True).encode(),mtime=0))
    return number,paths


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--watch',action='store_true')
    parser.add_argument('--commit',action='store_true')
    parser.add_argument('--follow-current',action='store_true',help='follow published successor epochs from the sole supervisor')
    args=parser.parse_args();last=None
    while True:
        if args.follow_current:
            from open_image_watch import published_run
            args.raw=published_run(args.raw)
        number=read(args.raw/'stream-publication.json.gz')['batch']
        cursor=(str(args.raw.resolve()),number)
        if cursor!=last:
            number,paths=render(args.raw)
            relative=[str(p.relative_to(ROOT))for p in paths]
            if args.commit and subprocess.check_output(['git','status','--porcelain','--',*relative],cwd=ROOT):
                subprocess.run([sys.executable,'-P','/tmp/wk-commit-explicit-step.py',
                    f'WK: published open-image frontier through batch{number}; preserve actual scope refusals and separate body/load PCs',
                    *relative],cwd=ROOT,check=True)
            print(f'frontier through batch{number}; compiler calls0 KVM calls0',flush=True)
            last=cursor
        if not args.watch:return
        time.sleep(30)


if __name__=='__main__':main()
