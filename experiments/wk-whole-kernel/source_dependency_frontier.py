"""Rank original-IR dependencies without changing open-boundary verdicts.

The canonical inventory predates lowering/inlining. Its internal call edges
are source worklist evidence, not the dependencies of a loaded BPF object.
Indirect and external calls remain explicitly unresolved in this projection.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

from reachability import Reachability


def read(path, delimiter=','):
    return list(csv.DictReader(path.open(), delimiter=delimiter))


def graph_from_inventory(inventory):
    names = {row['id']: row['function'] for row in inventory}
    if len(names) != len(inventory) or len(set(names.values())) != len(names):
        raise ValueError('original inventory has duplicate identities')
    graph = {}
    for row in inventory:
        graph[row['function']] = dict(
            callees=','.join(names[i] for i in row['internal_callees'].split(',') if i),
            indirect=row['indirect_calls'])
    return graph


def project(inventory, verdicts, linked, busybox, scheduler):
    graph = graph_from_inventory(inventory)
    if set(graph) != set(verdicts):
        raise ValueError('census and original inventory populations differ')
    compiled = {name for name, row in verdicts.items() if row['after_compiled'] == '1'}
    own = {name for name, row in verdicts.items() if row['after_own'] == 'admitted'}
    missing = set(graph) - compiled
    reverse = {name: dict(callees='', indirect='0') for name in graph}
    callers = {name: set() for name in graph}
    for name, row in graph.items():
        for target in filter(None, row['callees'].split(',')):
            callers[target].add(name)
    for name, names in callers.items():
        reverse[name]['callees'] = ','.join(sorted(names))
    back = Reachability(reverse)
    ranking = []
    for name in missing:
        # Exclude self even in a recursive component. A compiled root cannot
        # be this uncompiled body, but all-roots counts must also exclude it.
        roots = back(name)[0] - {name}
        ranking.append(dict(callee=name,
            compiled_roots=len(roots & compiled),
            own_admitted_roots=len(roots & own), linked_roots=len(roots & linked),
            busybox_compiled_roots=len(roots & busybox & compiled),
            scheduler_compiled_roots=len(roots & scheduler & compiled),
            direct_compiled_callers=len(callers[name] & compiled),
            original_roots=len(roots), frozen_compile_cause=verdicts[name]['after_cause']))
    ranking.sort(key=lambda row: (-row['compiled_roots'], row['callee']))
    forward = Reachability(graph)
    roots = []
    for row in inventory:
        name = row['function']
        members, external, indirect = forward(name)
        if external:
            raise ValueError('internal inventory edge lacks an original body')
        absent = (members - {name}) & missing
        roots.append(dict(function=name, compiled=int(name in compiled),
            own_admitted=int(name in own), linked=int(name in linked),
            BusyBox=int(name in busybox), scheduler=int(name in scheduler),
            source_internal_callees_uncompiled=len(absent),
            reaches_source_indirect_call=int(indirect),
            source_external_calls=int(row['donor_calls']),
            source_assembly_sites=int(row['asm_sites'])))
    return graph, ranking, roots


def write(path, rows, fields=None):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    data = stream.getvalue().encode()
    if len(data) > 1_000_000:
        raise ValueError('split evidence CSV before publication: ' + str(path))
    path.write_bytes(data)


def parts(directory, stem, rows):
    # Bound by actual serialized bytes, not an assumed average row length.
    fields = list(rows[0])
    batch, size, number = [], len(','.join(fields).encode()) + 1, 1
    for row in rows:
        stream = io.StringIO(newline='')
        csv.DictWriter(stream, fieldnames=fields, lineterminator='\n').writerow(row)
        length = len(stream.getvalue().encode())
        if batch and size + length > 990_000:
            write(directory / f'{stem}-{number:02}.csv', batch)
            batch, size, number = [], len(','.join(fields).encode()) + 1, number + 1
        batch.append(row)
        size += length
    if batch:
        write(directory / f'{stem}-{number:02}.csv', batch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--census', type=Path, required=True)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--busybox', type=Path, required=True)
    parser.add_argument('--scheduler', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    args = parser.parse_args()
    census_paths = sorted(args.census.glob('matched-functions-*.csv'))
    verdicts = {row['function']: row for path in census_paths for row in read(path)}
    ledger = read(args.ledger)
    busybox = {row['function'] for row in read(args.busybox, '\t')}
    scheduler = {row['function'] for row in read(args.scheduler) if row['module'] == 'kernel/sched'}
    graph, ranking, roots = project(read(args.inventory, '\t'), verdicts,
        {row['function'] for row in ledger}, busybox, scheduler)
    args.out.mkdir(parents=True, exist_ok=True)
    parts(args.out, 'uncompiled-callees', ranking)
    parts(args.out, 'source-functions', roots)
    scopes = []
    for scope, subset in [('whole image', roots), ('BusyBox', [r for r in roots if r['BusyBox']]),
                          ('kernel/sched', [r for r in roots if r['scheduler']])]:
        scopes.append(dict(scope=scope, originals=len(subset),
            compiled=sum(r['compiled'] for r in subset),
            compiled_with_uncompiled_source_callee=sum(bool(r['compiled'] and r['source_internal_callees_uncompiled']) for r in subset),
            own_with_uncompiled_source_callee=sum(bool(r['own_admitted'] and r['source_internal_callees_uncompiled']) for r in subset),
            linked_with_uncompiled_source_callee=sum(bool(r['linked'] and r['source_internal_callees_uncompiled']) for r in subset),
            compiled_reaches_indirect_call=sum(bool(r['compiled'] and r['reaches_source_indirect_call']) for r in subset)))
    write(args.out/'counts.csv', scopes)
    sources = [args.inventory, *census_paths, args.ledger, args.busybox, args.scheduler]
    write(args.out/'inputs.csv', [dict(path=str(path), bytes=path.stat().st_size,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for path in sources])
    receipt = dict(scope='source worklist; no loaded-object dependency or closure verdict',
        original_edges=sum(len(list(filter(None, r['callees'].split(',')))) for r in graph.values()),
        originals=len(graph), uncompiled_callees=len(ranking), compiler_calls=0, KVM_calls=0,
        native_exemptions=0, inputs=read(args.out/'inputs.csv'))
    (args.raw/'source-dependency-frontier.json.gz').write_bytes(gzip.compress(json.dumps(receipt).encode(), mtime=0))
    print(json.dumps(dict(counts=scopes, top=ranking[:12]), indent=2))


if __name__ == '__main__':
    main()
