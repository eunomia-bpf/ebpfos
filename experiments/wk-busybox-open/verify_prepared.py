#!/usr/bin/env python3
"""Load one already prepared scoped batch; the parent reuses exact P9 receipts."""
import argparse
from collections import Counter
import copy
import csv
import gzip
import importlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def packed(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value,sort_keys=True).encode(),mtime=0))


def fully_compiled(rows, records):
    from reachability import Reachability
    graph={r['function']:r for r in records};by_name={r['function']:r for r in rows.values()}
    reach=Reachability(graph);eligible=set()
    for index,row in rows.items():
        if not row.get('compiled') or row.get('native_entry'):continue
        members,external,indirect=reach(row['function'])
        if not external and not indirect and all(by_name.get(n,{}).get('compiled') for n in members):
            eligible.add(index)
    return eligible


def select(parent, roots, limit):
    rows={int(row['id']):row for row in map(json.loads,gzip.open(parent/'per-function.jsonl.gz','rt'))}
    with gzip.open(parent/'source-functions.tsv.gz','rt') as stream:
        eligible=fully_compiled(rows,list(csv.DictReader(stream,delimiter='\t')))
    selected=[]
    for path in sorted((parent/'load-objects').glob('*.o.gz'),key=lambda p:int(p.name.split('.')[0])):
        index=int(path.name.split('.')[0]);row=rows[index]
        if row['function'] in roots and index in eligible:
            selected.append(index)
        if len(selected)==limit:break
    return {index:copy.deepcopy(rows[index]) for index in selected}


def measure(args):
    parent=args.parent.resolve();build=args.build.resolve();raw=args.raw.resolve()
    identity=read(parent/'identity.json.gz')
    frozen=build/'sources'/identity['git']/'experiments/wk-whole-kernel'
    sys.path.insert(0,str(frozen))
    runner=importlib.import_module('run');runner.ROOT=ROOT
    from cache import Cache, key
    from busybox_coverage import trace_names
    from subprograms import configure_names, collect_evidence
    from retention import load_records
    from report import cause, owner
    from publication import submit
    rows=({r['id']:r for r in read(raw/'selected-before.json.gz')} if args.audit_existing else
          select(parent,trace_names(ROOT/'experiments/m2-busybox-set/canonical-executed.tsv'),args.limit))
    if not rows:raise ValueError('no real compiled root load objects are ready')
    # Reuse the existing changed-image/native-input refusal with the scoped
    # identity's spelling; numeric call IDs must belong to this actual image.
    selected=copy.deepcopy(identity)
    selected['input']['native-set.def']=identity['input']['native_set']
    runner.configure_image(argparse.Namespace(kernel_build=Path(identity['kernel_build']),
        native_set=Path(identity['native_set'])),identity=selected)
    raw.mkdir(exist_ok=args.audit_existing);(raw/'load-objects').mkdir(exist_ok=args.audit_existing)
    guest_build=ROOT/'.build'/raw.name;guest_build.mkdir(exist_ok=args.audit_existing)
    for name in ('loader','result-codec'):
        if (build/name).is_file() and not (guest_build/name).exists():
            (guest_build/name).symlink_to(build/name)
    for name in ('field-authority.tsv.gz','function-debug-names.tsv.gz'):
        (raw/name).write_bytes((parent/name).read_bytes())
    for index in rows:
        path=raw/'load-objects'/f'{index}.o.gz'
        if not path.exists():path.symlink_to(parent/'load-objects'/f'{index}.o.gz')
    with gzip.open(raw/'function-debug-names.tsv.gz','rt') as stream:
        configure_names(line.rstrip('\n').split('\t') for line in stream)
    runner.CACHE=Cache(ROOT/'results/wk-cache',raw)
    runner.CACHE.context=dict(image=identity['input']['image.bzImage'],btf=identity['input']['vmlinux.btf'])
    identity.update(parent=str(parent),scope='one prepared-object batch; partial own-body evidence only',
                    selected_roots=len(rows),entries_executed=False)
    if not args.audit_existing:
        packed(raw/'identity.json.gz',identity)
        packed(raw/'selected-before.json.gz',list(rows.values()))
    output=ROOT/'docs/history/wk-runs'/raw.name
    output.mkdir(exist_ok=args.audit_existing)
    analysis=output/'analysis.md';counts=output/'counts.csv'
    analysis.write_text(f'''# Prepared BusyBox batch

This partial batch loads {len(rows)} already prepared root objects from
`{parent.relative_to(ROOT)}` using its frozen compiler/loader, matching image,
four guest CPUs, 4,096 MiB and unchanged verifier limits. No source unit is
compiled or changed. The parent remains active and can reuse the exact P9
receipts; no total admission or closure result is claimed. Entries never run.
Raw: `{raw.relative_to(ROOT)}/`. [Key counts](counts.csv). Admission pending.
''')
    counts.write_text(f'metric,value\nselected_roots,{len(rows)}\nown_body_admitted,pending\nclosure_complete,unmeasured\n')
    submit(ROOT,[str(path.relative_to(ROOT)) for path in (analysis,counts)])
    try:
        if not args.audit_existing:runner.verify_all(guest_build,raw,list(rows),rows,1,args.limit)
        # Independently replay every raw triplet before reporting named bodies.
        restored=read(raw/'selected-before.json.gz');restored={r['id']:r for r in restored}
        inputs=read(raw/'verdict-cache-inputs.json.gz');seen=set();exact=0
        for archive in (raw/'kvm').glob('*.tar.gz'):
            for index,payload in load_records(archive):
                if set(payload)!={'json','verifier','libbpf'} or index in seen:
                    raise ValueError('incomplete or duplicate prepared-batch receipt')
                seen.add(index)
                runner.apply_verdict(restored[index],json.loads(payload['json']),
                    payload['verifier'].decode(errors='replace'),payload['libbpf'].decode(errors='replace'))
                protocol=inputs['object_protocols'][str(index)]
                expected=key(dict(object=inputs['objects'][str(index)],image=inputs['image'],
                    btf=inputs['btf'],loader=inputs['loader'],protocol=protocol))
                saved=runner.CACHE.read_packed_record(expected)
                if saved:
                    if saved[1]!=payload:raise ValueError('prepared-batch cache receipt differs')
                    exact+=1
                if args.audit_existing:
                    runner.apply_verdict(rows[index],json.loads(payload['json']),
                        payload['verifier'].decode(errors='replace'),payload['libbpf'].decode(errors='replace'))
                    rows[index]['verdict_cache_key']=expected
        if seen!=set(rows):raise ValueError('prepared-batch terminal records missing')
        collect_evidence(rows.values());collect_evidence(restored.values())
        if any(rows[i]['admitted']!=restored[i]['admitted'] for i in rows):
            raise ValueError('prepared-batch named-body replay differs')
        runner.packed_rows(raw/'per-function.jsonl.gz',list(rows.values()))
        packed(raw/'audit.json.gz',dict(complete_triplets=len(seen),exact_receipts=exact,named_body_matches=True))
        fields=['function','compiled','own_body_admitted','own_body_verdict','cause','owner']
        data=[]
        for row in rows.values():
            diagnostic='' if row['admitted'] else cause(row)
            data.append(dict(function=row['function'],compiled=row['compiled'],
                own_body_admitted=row['admitted'],own_body_verdict=row['own_body_verdict'],
                cause=diagnostic,owner=owner(diagnostic,[]) if diagnostic else ''))
        with (output/'functions.csv').open('w') as stream:
            writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(data)
        grouped=Counter(r['cause'] for r in data if not r['own_body_admitted'])
        with (output/'causes.csv').open('w') as stream:
            writer=csv.writer(stream,lineterminator='\n');writer.writerow(['cause','owner','functions'])
            writer.writerows((c,owner(c,[]),n) for c,n in grouped.most_common())
            for diagnostic in ('dependency not compiled','codegen: unimplemented opcode',
                               'inline assembly: typed CPU/context storage binding required'):
                if diagnostic not in grouped:writer.writerow([diagnostic,owner(diagnostic,[]),0])
        admitted=sum(r['admitted'] for r in rows.values())
        counts.write_text(f'metric,value\nselected_roots,{len(rows)}\ncompiled,{len(rows)}\nown_body_admitted,{admitted}\nclosure_complete,unmeasured\nterminal_triplets,{len(seen)}\nexact_cache_receipts,{exact}\ncompiler_calls,0\n')
        analysis.write_text(analysis.read_text().replace('Admission pending.',
            f'**{admitted}/{len(rows)} selected own bodies admitted**; closure remains unmeasured. '
            'Every terminal triplet and named success replays from compressed raw. '
            '[Named verdicts](functions.csv), [normalized causes/owners](causes.csv). '
            'This selection is prepared-object availability, not a representative sample or full cohort result.'))
        submit(ROOT,[str(path.relative_to(ROOT)) for path in (analysis,counts,output/'functions.csv',output/'causes.csv')])
        print('prepared batch audited',len(rows),'own bodies',admitted,'exact receipts',exact,flush=True)
    finally:
        runner.CACHE.close(False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('parent','build','raw'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--limit',type=int,default=128)
    parser.add_argument('--audit-existing',action='store_true',help='replay saved triplets; no guest or compilation')
    measure(parser.parse_args())
