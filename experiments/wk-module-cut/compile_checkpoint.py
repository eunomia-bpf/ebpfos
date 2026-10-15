"""Publish a complete module compiler cohort without claiming verifier results."""
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from module_readiness import table_parts
from publication import submit
from report import enrich_compiler_failures,owner


def emit(raw,output,members,module,previous=None,*,publish=False,update_status=False):
    snapshot=raw/'root-compile-checkpoint.json.gz'
    if not snapshot.exists():return None
    with members.open() as stream:
        expected={r['function'] for r in csv.DictReader(stream) if r['module']==module}
    payload=json.load(gzip.open(snapshot,'rt'));rows=payload['roots']
    if len(rows)!=len(expected) or {r['function'] for r in rows}!=expected:
        raise ValueError('compiler checkpoint differs from complete named module cohort')
    rows=[dict(r) for r in rows]
    enrich_compiler_failures(raw,rows)
    baseline={}
    if previous:
        for path in previous.glob('functions-*.csv'):
            with path.open() as stream:
                baseline.update({r['function']:r['compiled']=='True' for r in csv.DictReader(stream)
                                 if r['module']==module})
        if set(baseline)!=expected:raise ValueError('compiler checkpoint baseline cohorts differ')
    compiled=sum(bool(r['compiled']) for r in rows)
    gained=sum(not baseline[r['function']] and r['compiled'] for r in rows) if baseline else None
    lost=sum(baseline[r['function']] and not r['compiled'] for r in rows) if baseline else None
    counts=dict(functions=len(rows),compiled=compiled,compiler_failures=len(rows)-compiled,
        previous_compiled=sum(baseline.values()) if baseline else 'unavailable',
        gained=gained if baseline else 'unavailable',lost=lost if baseline else 'unavailable',
        terminal_compile_rows_restored=sum(bool(r.get('compilation_cached')) for r in rows),
        own_body_admitted='pending',closure_complete='pending')
    records=[];causes=Counter()
    for r in sorted(rows,key=lambda r:r['function']):
        cause='compiled' if r['compiled'] else r['compiler_cause']
        if not r['compiled']:causes[cause]+=1
        before=baseline.get(r['function'])
        movement='uncompared' if before is None else ('unchanged' if before==bool(r['compiled'])
                     else 'gained compilation' if r['compiled'] else 'lost compilation')
        records.append(dict(function=r['function'],compiled=bool(r['compiled']),
            previous_compiled=before if before is not None else '',movement=movement,
            compiler_cause=cause,owner='' if r['compiled'] else owner(cause,[]),
            terminal_compile_restored=bool(r.get('compilation_cached'))))
    for mandatory in ['assembly: inline asm','codegen: unimplemented opcode']:causes.setdefault(mandatory,0)
    groups=[dict(cause=k,functions=v,scope='compiler first stop')
            for k,v in sorted(causes.items(),key=lambda p:(-p[1],p[0]))]
    groups.append(dict(cause='dependency not compiled',functions='pending',scope='load/closure not measured'))
    output.mkdir(parents=True,exist_ok=True)
    table_parts(output,'functions',records)
    for filename,data in [('causes.csv',groups),('counts.csv',[dict(metric=k,value=v) for k,v in counts.items()])]:
        with (output/filename).open('w') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator='\n')
            writer.writeheader();writer.writerows(data)
        if (output/filename).stat().st_size>1_000_000:raise ValueError('compiler extract exceeds 1 MB')
    raw_path=str(snapshot.relative_to(ROOT))
    (output/'analysis.md').write_text(f'''# {module}: complete compiler checkpoint

**{compiled}/{len(rows)} originals compiled;{len(rows)-compiled} compiler failures. Own-body admission and closure remain pending in this checkpoint.** [Every function and named compile delta](functions-01.csv), [cause-first compiler classes](causes.csv), [counts/cache restores](counts.csv). The complete named cohort is required; a prefix cannot replace its denominator.

Against `{previous.name if previous else 'no baseline'}`: {gained} compile gains,{lost} losses. {counts['terminal_compile_rows_restored']} rows restore terminal compilation receipts; this is not a count of all stage-cache hits or saved time. Recorded identities determine which compiler and registered boundary inputs changed; this pair alone does not isolate one compiler rule. Actual later-stage/verifier results will supersede this compiler-only extract. Native bodies receive no eBPF credit, and missing real callees will remain dependency obligations rather than placeholders.

Raw: `{raw_path}` and the adjacent compressed compiler logs. This extractor adds zero compiler/KVM calls and copies no canonical input. The existing whole-image and scoped batches continue. The snapshot predates verifier joining, so it does not infer admission, closure, real-entry execution, or per-call costs. The dependency row is explicitly pending rather than zero.
''')
    paths=[str(p.relative_to(ROOT)) for p in output.iterdir() if p.is_file()] if publish else []
    if update_status:
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text()
        target=next((line for line in text.splitlines() if line.startswith('Target **kernel/sched')),None)
        if target and str(output.relative_to(ROOT)) not in target:
            detail=f" Compiler-only checkpoint: **{compiled}/{len(rows)}** ({gained} gains/{lost} losses); own-body/closure pending. [CSV](../../{(output/'analysis.md').relative_to(ROOT)})."
            status.write_text(text.replace(target,target+detail));paths.append(str(status.relative_to(ROOT)))
    if publish:submit(ROOT,paths)
    return counts
