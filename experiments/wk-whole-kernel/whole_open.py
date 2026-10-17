"""Stream the independent-body census to real KVM and RT, using WK's P9 caches.

No IR transformation lives here. The checked NativeSet LLVM pass owns imports;
ordinary source outlining may retain its actual generated helpers.
"""
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys


def csv_bytes(fields, rows):
    stream=io.StringIO();writer=csv.DictWriter(stream,fields,lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    data=stream.getvalue().encode()
    if len(data)>1000000:raise ValueError('key CSV exceeds 1 MB')
    return data


def verdict_record(row):
    from report import cause, owner
    label='' if row.get('admitted') else cause(row)
    return dict(id=row['id'],function=row['function'],compiled=int(row['compiled']),
        own_body_verdict=row.get('own_body_verdict','not_compiled'),load_rc=row.get('rc',''),
        cause=label,instruction=row.get('verifier_instruction',''),
        load_instruction=row.get('load_verifier_instruction',''),
        owner=owner(label,[]) if label else '')


def class_rows(rows):
    from report import cause, owner, page_clusters
    classes=Counter(cause(r) for r in rows if not r.get('admitted'))
    ranked=[dict(cause=c,functions=n,owner=owner(c,[]))
        for c,n in sorted(classes.items(),key=lambda p:(-p[1],p[0]))]
    return page_clusters(ranked,max_rows=len(ranked)+3)


def publish(runner, args, raw, identity, rows, roots, number, batch, audit):
    from report import cause, owner
    root=runner.ROOT
    out=root/'experiments/wk-whole-kernel/open-image'/raw.name
    out.mkdir(parents=True,exist_ok=True)
    selected=sorted((r for r in rows.values() if r['function'] in roots),key=lambda r:r['id'])
    counts=dict(total=20965,completed=len(selected),pending=20965-len(selected),
        compiled=sum(bool(r.get('compiled')) for r in selected),
        own_body_admitted=sum(r.get('own_body_verdict')=='admitted' for r in selected),
        complete_load_admitted=sum(r.get('rc')==0 and r.get('admitted',False) for r in selected),
        entries_executed=0,closed_compiled_image='not measured in open-boundary mode')
    fields=['id','function','compiled','own_body_verdict','load_rc','cause','instruction','load_instruction','owner']
    data=[verdict_record(row) for row in batch]
    table=out/f'batch-{number:04d}.csv';table.write_bytes(csv_bytes(fields,data))
    admitted=[dict(id=r['id'],function=r['function'],complete_load_admitted=int(r.get('rc')==0),
        unit=f"{raw.relative_to(root)}/units/{r['id']}.bc.gz",
        object=f"{raw.relative_to(root)}/objects/{r['id']}.o.gz",
        load_object=f"{raw.relative_to(root)}/batches/{number:04d}/load-objects/{r['id']}.o.gz",
        fields=f"{raw.relative_to(root)}/batches/{number:04d}/link/{r['id']}/field-authority.tsv.gz")
        for r in batch if r.get('own_body_verdict')=='admitted']
    offers=out/f'rt-admitted-{number:04d}.csv'
    offers.write_bytes(csv_bytes(['id','function','complete_load_admitted','unit','object','load_object','fields'],admitted))
    totals=out/'counts.csv';totals.write_bytes(csv_bytes(['metric','value'],[dict(metric=k,value=v) for k,v in counts.items()]))
    classrows=class_rows(selected)
    causes=out/'classes.csv';causes.write_bytes(csv_bytes(['cause','functions','owner'],classrows))
    analysis=out/'analysis.md'
    analysis.write_text(f'''# Whole-image independent-body open boundary

**{counts['own_body_admitted']:,} own-body admitted / {counts['compiled']:,} compiled / {counts['completed']:,} completed of20,965; {counts['pending']:,} pending.**
{counts['complete_load_admitted']:,} complete objects admit. Entry execution and per-call cost are unmeasured in this census.
Compiler `{identity['git']}`, image `{identity['input']['image']}`;4 CPUs,4,096MiB,unchanged limits.
The inherited L1 subprogram cap is2048 versus upstream256; no budget was changed for this run.

Each original body is tested separately. Every other original Linux body must be an actual checked native import;
unregistered/unsupported edges refuse. Generated outlining retains real helper code. There are no placeholder bodies.
Named per-subprogram success markers establish own-body admission; a later helper rejection can still refuse the complete object.
This open boundary does not establish an all-eBPF closure or admission on an unmodified upstream kernel.

Raw `{raw.relative_to(root)}/`: compressed compiler receipts/real final units and objects; each `batches/NNNN/`
contains actual KVM archives, exact verdict-cache keys and independently replayed receipt audit.
Latest batch audit: `{audit}`. P9 terminal compile, preparation and object/image/protocol verdict caches are used.
Cached verdicts retain their actual preceding KVM receipts; no host build is counted as verification.

RT: consume every `rt-admitted-NNNN.csv` here immediately, using `complete_load_admitted` to distinguish whole-object readiness.
The files name the actual compressed final units, objects and linked write authority. These are offers, not new links.
Per-batch verdicts are `batch-NNNN.csv`; cumulative counts/classes are adjacent CSVs.
The remaining functions stay pending and are not counted as failures. This list refreshes after each batch;
committed compiler changes trigger the next content-addressed refresh after the current census.
''')
    status=root/'experiments/wk-whole-kernel/STATUS.md'
    text=status.read_text();prefix='Open-boundary whole image:'
    line=(f'{prefix} **{counts["own_body_admitted"]:,} own admitted /{counts["compiled"]:,} compiled /'
          f'{counts["completed"]:,} completed of20,965**;{counts["pending"]:,} pending. '
          f'[Immediate RT list/CSV](open-image/{raw.name}/analysis.md). Checked native callees;compiled closure/entry execution separate.')
    lines=text.splitlines();existing=next((i for i,l in enumerate(lines) if l.startswith(prefix)),None)
    if existing is None:lines.insert(2,line+'\n')
    else:lines[existing]=line
    status.write_text('\n'.join(lines)+'\n')
    selected_paths=[table,offers,totals,causes,analysis,status]
    subprocess.run([sys.executable,'-P','/tmp/wk-commit-explicit-step.py',
        f'WK: open-image batch {number}; {counts["own_body_admitted"]} named own admissions handed to RT',
        *[str(p.relative_to(root)) for p in selected_paths]],cwd=root,check=True)
    runner.packed(raw/'stream-publication.json.gz',json.dumps(dict(counts=counts,
        batch=number,analysis=str(analysis.relative_to(root)),rt_list=str(offers.relative_to(root)))).encode())
    return counts


def measure(runner,args,build,raw,prepared,inventory,rows,by_name,roots,identity,compile_group,audit):
    from subprograms import collect_evidence,configure_names
    from report import enrich_compiler_failures,refresh_preparation_failures
    # Keep source write permissions; linked_authority adds only the actual
    # retained-unit writes. Both tables enter the existing load/cache protocol.
    fields,scalar,sites=(build/n for n in ['field-authority.tsv','scalar-authority.tsv','write-sites.tsv'])
    rc,text=runner.cached_command('image/field-authority',[
        build/'field-tool','--input',prepared,'--btf',runner.image_btf(),
        '--table',scalar,'--report',sites,'--load-table',fields],raw/'field-authority.gz',
        {'unit':prepared,'btf':runner.image_btf()},{'scalar':scalar,'sites':sites,'fields':fields},timeout=1800)
    if rc:raise RuntimeError(text[-2000:])
    for p in [fields,scalar,sites]:runner.packed(raw/(p.name+'.gz'),p.read_bytes())
    rc,names=runner.cached_command('image/source-names',[
        build/'driver','--input',runner.CANONICAL/'linked-ir.bc','--out','/dev/null','--source-names'],
        raw/'source-names.gz',{'unit':runner.CANONICAL/'linked-ir.bc'}, {})
    if rc:raise RuntimeError(names[-2000:])
    configure_names(line.split('\t') for line in names.splitlines())
    identity['compiler']={p.name:runner.digest(p) for p in build.iterdir()
        if p.is_file() and (p.suffix=='.so' or p.name in {'bpf-codegen','units','driver','loader','linker','field-tool'})}
    runner.packed(raw/'identity.json.gz',json.dumps(identity).encode())
    # Scheduler first supplies a useful first handoff, then every remaining
    # canonical original, including roots otherwise provided as native.
    with (runner.ROOT/'experiments/wk-module-cut/large-members.csv').open() as stream:
        scheduler={r['function'] for r in csv.DictReader(stream) if r['module']=='kernel/sched'}
    ordered=sorted(roots,key=lambda n:(n not in scheduler,int(by_name[n]['id'])))
    batch_size=args.open_batch_size
    if batch_size<1:raise ValueError('positive open batch size required')
    for number,start in enumerate(range(0,len(ordered),batch_size)):
        group=ordered[start:start+batch_size]
        compile_group(group)
        current={int(by_name[n]['id']):rows[int(by_name[n]['id'])] for n in group}
        batchraw=raw/'batches'/f'{number:04d}';batchraw.mkdir(parents=True)
        for name in ['objects','units']:(batchraw/name).symlink_to(raw/name,target_is_directory=True)
        (batchraw/'field-authority.tsv.gz').symlink_to(raw/'field-authority.tsv.gz')
        runner.assemble_all(build,batchraw,prepared,[by_name[n] for n in group],current,
            args.load_jobs or args.jobs,indices=list(current),standalone_units=True)
        refresh_preparation_failures(batchraw,list(current.values()))
        ready=[i for i,r in current.items() if r['verification']=='ready']
        runner.verify_all(build,batchraw,ready,current,1,64)
        collect_evidence(current.values());enrich_compiler_failures(raw,list(current.values()))
        # audit() replays each actual archived JSON/verifier/libbpf triplet;
        # no additional load and no synthetic verdict is introduced.
        audit(runner,build,batchraw,current,ready,identity)
        runner.packed_rows(batchraw/'per-function.jsonl.gz',sorted(current.values(),key=lambda r:r['id']))
        runner.packed_rows(raw/'per-function.jsonl.gz',sorted(rows.values(),key=lambda r:r['id']))
        audited=json.loads(gzip.decompress((batchraw/'audit.json.gz').read_bytes()))
        counts=publish(runner,args,raw,identity,rows,roots,number,list(current.values()),audited)
        print('OPEN_IMAGE_CHECKPOINT '+json.dumps(counts,sort_keys=True),flush=True)
        runner.CACHE.release_completed_phase()
    runner.packed(raw/'result.json.gz',json.dumps(counts).encode())
    return counts
