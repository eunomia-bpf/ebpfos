#!/usr/bin/env python3
"""Join structured compiler graphs; never read source/IR text or emit code."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path


def combine(original, bound, lifted, assembly_graph):
    base = {r['function']: r for r in original['call_graph']}
    graph = {r['function']: dict(r) for r in bound['call_graph']}
    if not set(base) <= set(graph):
        raise ValueError('bound graph dropped original function declarations')
    if bound.get('image_functions') and Counter(original['image_functions']) != Counter(bound['image_functions']):
        raise ValueError('bound graph uses another recorded image denominator')
    # The assembly compiler's whole-module graph must preserve every original
    # body. Import only its added definitions, keeping the independent bound
    # graph's target edges and unresolved-target markers intact.
    emitted = {}
    for row in assembly_graph:
        name = row['caller']
        if row['kind'] == 'definition':
            emitted[name] = {'function': name, 'declaration': False, 'callees': [],
                             'indirect_sites': 0, 'assembly_sites': 0, 'intrinsics': []}
        elif row['kind'] == 'direct': emitted[name]['callees'].append(row['callee'])
        elif row['kind'] == 'indirect': emitted[name]['indirect_sites'] += 1
        elif row['kind'] == 'inline_assembly': emitted[name]['assembly_sites'] += 1
        else: raise ValueError(row)
    for name, row in base.items():
        if row['declaration']: continue
        candidate = emitted.get(name)
        if (not candidate or set(candidate['callees']) != set(row['callees']) or
                candidate['indirect_sites'] != row['indirect_sites'] or
                candidate['assembly_sites'] != row['assembly_sites']):
            raise ValueError(f'assembly graph changed an original body: {name}')
    added = set(emitted) - {n for n, r in base.items() if not r['declaration']}
    records = {r['function']: r for r in lifted['functions']}
    lifted_graph = {r['function']: r for r in lifted['call_graph']}
    if added != set(records):
        raise ValueError('added assembly bodies differ from selected idiom census')
    for name in added:
        if name in base and not base[name]['declaration']:
            raise ValueError(f'not a missing original source body: {name}')
        row = lifted_graph[name]
        if (row['declaration'] or set(row['callees']) != set(emitted[name]['callees']) or
                row['indirect_sites'] != emitted[name]['indirect_sites'] or
                row['assembly_sites'] != emitted[name]['assembly_sites']):
            raise ValueError(f'assembly graph/census disagree: {name}')
        graph[name] = row
    source_records = {r['function']: r for r in original['functions']}
    if set(source_records) & added:
        raise ValueError('assembly supplement would overwrite original idiom rows')
    source_records.update(records)
    # Typed dispatch can introduce defined helper bodies in addition to the
    # named binding nodes. Keep their edges and verification obligations, but
    # do not relabel generated code as another original kernel function.
    for name, row in graph.items():
        if name not in base and name not in added and not row['declaration'] and not row.get('binding'):
            row['compiler_generated'] = True
    return {**original, 'functions': [source_records[n] for n in sorted(source_records)],
            'call_graph': [graph[n] for n in sorted(graph)],
            'compilation_graph': {
                'original_linked_ir_definitions': sum(not r['declaration'] for r in base.values()),
                'original_image_names_without_ir_body': sum(n not in base or base[n]['declaration'] for n in original['image_functions']),
                'lifted_assembly_functions': sorted(added),
                'compiler_binding_nodes': sum(bool(r.get('binding')) for r in graph.values()),
                'compiler_helper_nodes': sum(bool(r.get('compiler_generated')) for r in graph.values()),
                'scope': 'Recorded original idioms plus selected read-only lifted-body census; compiler binding target graph retains incomplete target sets. No admission inferred from graph changes.'}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['original', 'bound', 'lifted', 'assembly-graph', 'out']:
        p.add_argument('--'+name, required=True, type=Path)
    args = p.parse_args()
    with args.assembly_graph.open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    result = combine(json.loads(args.original.read_text()), json.loads(args.bound.read_text()),
                     json.loads(args.lifted.read_text()), rows)
    args.out.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result['compilation_graph']))


if __name__ == '__main__': main()
