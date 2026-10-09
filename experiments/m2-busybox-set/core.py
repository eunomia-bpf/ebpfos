#!/usr/bin/env python3
"""Rank existing structured call graphs; report code, never kernel generation."""
import argparse
from collections import Counter, deque
import csv
import gzip
import io
import hashlib
import json
from pathlib import Path
import tarfile
from join_wk import iter_run_members, retained_run


def reachability(graph, roots):
    """Ancestor root bitsets on the SCC condensation; each root counts once."""
    if len(roots) != len(set(roots)):
        raise ValueError('image root names must be unique')
    names = sorted(set(graph) | set(roots) | {n for r in graph.values() for n in r['callees']})
    ids = {n: i for i, n in enumerate(names)}
    edges = [sorted({ids[n] for n in graph.get(k, {}).get('callees', [])}) for k in names]
    reverse = [[] for _ in names]
    for u, row in enumerate(edges):
        for v in row: reverse[v].append(u)
    seen, order = set(), []
    for start in range(len(names)):
        if start in seen: continue
        seen.add(start)
        stack = [(start, iter(edges[start]))]
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                order.append(node); stack.pop()
            elif child not in seen:
                seen.add(child); stack.append((child, iter(edges[child])))
    component, members = {}, []
    for start in reversed(order):
        if start in component: continue
        cid = len(members); group = []; stack = [start]; component[start] = cid
        while stack:
            node = stack.pop(); group.append(names[node])
            for child in reverse[node]:
                if child not in component:
                    component[child] = cid; stack.append(child)
        members.append(sorted(group))
    dag = [set() for _ in members]; indegree = [0] * len(members)
    for u, children in enumerate(edges):
        for v in children:
            a, b = component[u], component[v]
            if a != b: dag[a].add(b)
    for children in dag:
        for child in children: indegree[child] += 1
    masks = [0] * len(members)
    for bit, name in enumerate(roots): masks[component[ids[name]]] |= 1 << bit
    ready = deque(i for i, n in enumerate(indegree) if n == 0); visited = 0
    while ready:
        node = ready.popleft(); visited += 1
        for child in dag[node]:
            masks[child] |= masks[node]; indegree[child] -= 1
            if indegree[child] == 0: ready.append(child)
    assert visited == len(members)
    return {n: masks[component[i]] for i, n in enumerate(names)}, members


def brute(graph, roots):
    result = Counter()
    for root in roots:
        seen, pending = set(), [root]
        while pending:
            name = pending.pop()
            if name in seen: continue
            seen.add(name); pending.extend(graph.get(name, {}).get('callees', []))
        result.update(seen)
    return result


def read_graph(archive, member):
    with tarfile.open(archive) as tar:
        stream = tar.extractfile(member)
        data = stream.read()
    value = json.loads(data)
    return {r['function']: r for r in value['call_graph']}, sorted(value['image_functions']), hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--wk-run', type=Path, help='rank the saved WK preparation graph instead of the older compiled graph')
    args = p.parse_args(); args.out.mkdir(parents=True, exist_ok=True)
    prefix = args.archive.name.removesuffix('.tar.gz') + '/'
    original, roots, original_hash = read_graph(args.archive, prefix+'census.json')
    original_masks, _ = reachability(original, roots)
    if args.wk_run:
        storage = retained_run(args.wk_run)
        graph_path = (str(storage/'functions.tsv.gz') if storage.is_dir() else
                      str(storage)+':'+storage.name.removesuffix('.tar.gz')+'/functions.tsv.gz')
        graph_members = {name: gzip.decompress(stream.read()) for name, stream in
                         iter_run_members(args.wk_run, ('functions.tsv.gz',))}
        graph_data = graph_members['functions.tsv.gz']
        records = list(csv.DictReader(io.StringIO(graph_data.decode()), delimiter='\t'))
        graph = {r['function']: dict(function=r['function'],
                    callees=list(filter(None, r['callees'].split(','))), declaration=False,
                    indirect_sites=int(r['indirect']), assembly_sites=int(r['assembly']),
                    compiler_generated=r['function'].startswith('__ebpfos_')) for r in records}
        assert len(graph) == len(records)
        graph_hash = hashlib.sha256(graph_data).hexdigest()
    else:
        graph, current_roots, graph_hash = read_graph(args.archive, prefix+'compiled-census.json')
        assert roots == current_roots
    masks, components = reachability(graph, roots)
    # Independent traversal checks cyclic, missing-body and open-target roots
    # from the real graph; these checks grant no verifier outcome.
    samples = sorted(set(roots[::max(1, len(roots)//25)] +
                         [n for n in ['_raw_spin_lock', 'schedule', '_printk', 'verify_cpu', 'pipe_poll'] if n in roots]))
    expected = brute(graph, samples)
    sample_bits = [1 << roots.index(r) for r in samples]
    actual = {n: sum(bool(bits & bit) for bit in sample_bits) for n, bits in masks.items()}
    assert all(actual[n] == expected[n] for n in masks)
    rows = []; image_names = set(roots)
    scc = {n: len(group) for group in components for n in group}
    for name in sorted(masks, key=lambda n: (-masks[n].bit_count(), n)):
        row = graph.get(name)
        kind = ('unknown' if row is None else 'compiler_binding' if row.get('binding') else
                'compiler_helper' if row.get('compiler_generated') else
                'declaration' if row['declaration'] else 'defined')
        rows.append({'function': name, 'image_closures': masks[name].bit_count(),
                     'percent': f'{100*masks[name].bit_count()/len(roots):.4f}',
                     'original_direct_closures': original_masks.get(name, 0).bit_count(),
                     'kind': kind, 'image_function': int(name in image_names),
                     'scc_size': scc[name],
                     'unresolved_indirect_sites': row.get('indirect_sites', 0) if row else 0,
                     'opaque_assembly_sites': row.get('assembly_sites', 0) if row else 0})
    with (args.out/'ranked-functions.tsv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    core = [row for row in rows if row['image_function'] and row['image_closures'] > len(roots)//2]
    with (args.out/'majority-core.tsv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader(); writer.writerows(core)
    representative = sorted(components, key=lambda group: (-masks[group[0]].bit_count(), group[0]))
    core_group = next(group for group in components if '_raw_spin_lock' in group)
    common_nodes = set(brute(graph, ['_raw_spin_lock']))
    common_rows = [row for row in rows if row['function'] in common_nodes]
    with (args.out/'common-core.tsv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader(); writer.writerows(common_rows)
    core_info = {'seed': '_raw_spin_lock', 'scc_nodes': len(core_group),
                 'known_dependency_closed_nodes': len(common_nodes),
                 'image_functions': sum(row['image_function'] for row in common_rows),
                 'root_closures_containing_every_member': masks['_raw_spin_lock'].bit_count(),
                 'node_kinds': dict(Counter(row['kind'] for row in common_rows)),
                 'functions_with_unresolved_indirect': sum(bool(row['unresolved_indirect_sites']) for row in common_rows),
                 'functions_with_opaque_assembly': sum(bool(row['opaque_assembly_sites']) for row in common_rows),
                 'core_scc_members': core_group}
    assert all(masks[n] & masks['_raw_spin_lock'] == masks['_raw_spin_lock'] for n in common_nodes)
    summary = {'common_core': core_info, 'image_functions': len(roots), 'graph_nodes': len(graph), 'ranked_nodes': len(rows),
               'graph_archive': str(args.archive), 'original_graph_member': prefix+'census.json',
               'compiled_graph_member': None if args.wk_run else prefix+'compiled-census.json',
               'wk_graph': str(graph_path) if args.wk_run else None,
               'original_graph_sha256': original_hash, 'compiled_graph_sha256': graph_hash,
               'majority_core_functions': len(core), 'scc_count': len(components),
               'maximum_reach_scc': {'size': len(representative[0]), 'root_closures': masks[representative[0][0]].bit_count(),
                                     'members': representative[0]},
               'real_graph_brute_force_check_roots': samples,
               'top_functions': rows[:20],
               'scope': ('Recorded WK preparation edges; absent binding bodies remain external and no historical targets are injected. '
                         if args.wk_run else 'Known compiler edges including every recorded binding alternative; ')
                        + 'Open indirect/assembly/missing bodies remain incomplete. No dynamic call rate or admission inferred.'}
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k not in ['maximum_reach_scc','top_functions','common_core']}),flush=True)
    print(json.dumps(rows[:12]),flush=True)


if __name__ == '__main__': main()
