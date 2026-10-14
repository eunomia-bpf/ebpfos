#!/usr/bin/env python3
"""Derive native call edges from completed verdicts and a read-only LLVM census."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'experiments/wk-whole-kernel'))
from busybox_coverage import trace_names
from report import cause, owner


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def write_csv(path, rows):
    with path.open('w', newline='') as stream:
        writer=csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    assert path.stat().st_size <= 1000000 and b'\r' not in path.read_bytes()


def token(value):
    return value if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*|[0-9]+|[A-Za-z_0-9| ]+',value) else json.dumps(value)


def generate(parent, raw, output):
    summary=read(parent/'summary.json.gz')
    assert not summary['diagnostic']
    original={r['function']:r for r in map(json.loads,gzip.open(parent/'per-function.jsonl.gz','rt'))}
    auxiliary=read(parent/'busybox-worklist-readback/auxiliary-records.json.gz')
    recorded_blockers={r['callee']:r for r in summary['busybox']['blocking_callees']}
    admitted={n for n,r in original.items() if r['admitted']}|set(auxiliary['admitted'])
    assert len(admitted)==summary['admitted']+summary['auxiliary']['admitted']
    roots=trace_names(ROOT/'experiments/m2-busybox-set/canonical-executed.tsv')
    assert len(roots)==1012 and roots<=original.keys()
    graph={r['function']:r for r in csv.DictReader(gzip.open(parent/'functions.tsv.gz','rt'),delimiter='\t')}
    edges=defaultdict(set);kinds=defaultdict(set);bodies=set();unresolved=set()
    census=list(csv.DictReader(gzip.open(raw/'edges.tsv.gz','rt'),delimiter='\t'))
    prepared_bodies={r['caller'] for r in census if r['kind']=='body'}
    supplement=raw/'native-root-source.tsv.gz'
    if supplement.exists():
        census.extend(csv.DictReader(gzip.open(supplement,'rt'),delimiter='\t'))
    for row in census:
        source,target,kind=row['caller'],row['callee'],row['kind']
        if kind=='body':bodies.add(source)
        elif kind=='unresolved indirect call':unresolved.add(source)
        elif target:
            assert kind in {'direct call','native call','closed indirect target'}
            edges[source].add(target);kinds[source,target].add(kind)
    # Traverse admitted callees only. Every measured trace function is also
    # independently a source, even if another trace function calls it native.
    sources=set(roots);pending=list(roots)
    while pending:
        source=pending.pop()
        for target in edges[source]&admitted:
            if target not in sources:sources.add(target);pending.append(target)
    callers=defaultdict(set);paths=defaultdict(set)
    for source in sources:
        for target in edges[source]-admitted:callers[target].add(source)
    for root in sorted(roots):
        pending=[root];seen=set()
        while pending:
            source=pending.pop()
            if source in seen:continue
            seen.add(source)
            for target in edges[source]:
                if target in admitted:pending.append(target)
                else:paths[target].add(root)
    boundary=set(callers)
    baseline=read(raw/'baseline-definition.json.gz')
    native_entries={r['arguments'][1]:r for r in baseline['entries']}
    mapping={r['source']:r['native'] for r in baseline['sources']}
    selected={mapping.get(n,n) for n in boundary}
    entries=[]
    for native in sorted(selected):
        entries.append(native_entries.get(native,dict(macro='NATIVE_FUNCTION',arguments=[native,native,'0'])))
    definition=['/* SPDX-License-Identifier: GPL-2.0-only */',
        '/* Generated from completed WK 184705Z verdicts: direct calls and closed targets.',
        ' * Registration candidates, not evidence of native registration or eBPF admission.',
        ' * Each trace root must retain its original body for its independent eBPF test.',
        ' * Preserve matching-image BTF contracts; reject unavailable native originals. */']
    for row in entries:
        definition.append(row['macro']+'('+', '.join(token(a) for a in row['arguments'])+')')
    primary={r['arguments'][0] for r in entries}
    for source,native in sorted(mapping.items()):
        if native in selected and source not in primary:
            definition.append('NATIVE_ALIAS('+token(source)+', '+token(native)+')')
    for row in baseline['contracts']:
        if row['arguments'][0] not in selected:continue
        args=[token(a) for a in row['arguments']]
        if row['macro'] in {'NATIVE_ARG','NATIVE_POINTEE_TAG'}:args[2]=json.dumps(row['arguments'][2])
        definition.append(row['macro']+'('+', '.join(args)+')')
    output.mkdir(parents=True,exist_ok=True)
    (output/'native-boundary.def').write_text('\n'.join(definition)+'\n')
    rows=[]
    for name in sorted(boundary,key=lambda n:(-len(paths[n]),n)):
        record=original.get(name) or auxiliary['rows'].get(name,{}).get('row',{})
        if graph.get(name,{}).get('native_entry'):why,lane='provided native; no eBPF admission','Native set'
        elif name not in original and name in recorded_blockers:
            # Auxiliary recovery keeps compiler rows and named successes;
            # the completed blocker census holds their terminal load causes.
            blocker=recorded_blockers[name];why=blocker['cause'];lane=blocker['owner']
        elif record:
            why=cause(record);lane=owner(why,[])
            if why=='pending':why,lane='own body not checked; terminal diagnostic unavailable','P/U/V/SC (callees)'
        else:why,lane='no recorded eBPF body/verdict','P / SC'
        rows.append(dict(function=name,native_symbol=mapping.get(name,name),cause=why,owner=lane,
            callers=len(callers[name]),busybox_paths=len(paths[name]),trace_function=int(name in roots),
            source_body=int(name in bodies),edge_kinds='; '.join(sorted(set().union(*(kinds[s,name] for s in callers[name])))),
            existing_native_entry=int(mapping.get(name,name) in native_entries)))
    write_csv(output/'boundary.csv',rows)
    write_csv(output/'sources.csv',[dict(function=n,trace_function=int(n in roots),previous_own_admitted=int(n in admitted),
        source_body=int(n in bodies),source_origin='completed prepared IR' if n in prepared_bodies else 'same pinned canonical IR',
        unresolved_indirect=int(n in unresolved)) for n in sorted(sources)])
    groups=Counter((r['cause'],r['owner']) for r in rows)
    normalized=Counter(r['cause'] for r in rows)
    write_csv(output/'causes.csv',[dict(cause=c,functions=v,owners=json.dumps({o:n for (why,o),n in groups.items() if why==c},sort_keys=True))
        for c,v in sorted(normalized.items(),key=lambda r:(-r[1],r[0]))])
    totals=dict(parent=parent.name,trace_functions=len(roots),measurement_sources=len(sources),
        admitted_support_functions=len(sources-roots),previous_trace_own_admitted=len(roots&admitted),
        boundary_functions=len(boundary),native_symbols=len(selected),
        existing_native_symbols=len(selected&native_entries.keys()),
        trace_functions_also_boundary=len(boundary&roots),
        measurement_sources_with_unresolved_indirect=len(sources&unresolved),
        measurement_sources_without_prepared_body=sorted(sources-prepared_bodies),
        measurement_sources_without_original_body=sorted(sources-bodies),
        boundary_by_owner=dict(Counter(r['owner'] for r in rows)),
        boundary_without_source_body=sum(n not in bodies for n in boundary),
        boundary_non_identifier_symbols=sorted(n for n in selected if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',n)),
        excluded_noncall_dependency_pairs=sum(len(set(graph.get(n,{}).get('callees','').split(','))-{''}-edges[n]) for n in sources))
    write_csv(output/'counts.csv',[dict(metric=k,value=json.dumps(v,sort_keys=True)) for k,v in totals.items()])
    (raw/'boundary-calculation.json.gz').write_bytes(gzip.compress(json.dumps(dict(totals=totals,
        callers={n:sorted(v) for n,v in callers.items()},paths={n:sorted(v) for n,v in paths.items()}),sort_keys=True).encode(),mtime=0))
    (raw/'boundary.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    return totals


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',type=Path,required=True)
    parser.add_argument('--raw',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(generate(args.parent,args.raw,args.output),sort_keys=True))
