#!/usr/bin/env python3
"""Rank saved WK open call sites with M2's existing reachability analysis."""
import argparse
from collections import defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'm2-busybox-set'))
from core import brute, reachability
from join_wk import iter_run_members


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wk-run', required=True, type=Path)
    parser.add_argument('--m2-ranking', required=True, type=Path)
    parser.add_argument('--core-csv', required=True, type=Path)
    parser.add_argument('--csv', required=True, type=Path)
    parser.add_argument('--effects-csv', type=Path,
                        help='Rank retained unknown source writers by reach, not store frequency')
    parser.add_argument('--raw', required=True, type=Path)
    args = parser.parse_args()
    with tarfile.open(args.m2_ranking) as archive:
        member = next(m for m in archive if m.name.endswith('/ranked-functions.tsv'))
        saved_ranking = list(csv.DictReader(io.TextIOWrapper(archive.extractfile(member)), delimiter='\t'))
    roots = sorted(r['function'] for r in saved_ranking if r['image_function'] == '1')
    with args.core_csv.open() as stream:
        core = {r['function'] for r in csv.DictReader(stream) if r['image_function'] == '1'}
    needed = ('functions.tsv.gz', 'field-bindings.json.gz', 'static-bindings.json.gz')
    data = {name: gzip.decompress(stream.read()) for name, stream in iter_run_members(args.wk_run, needed)}
    functions = list(csv.DictReader(io.StringIO(data['functions.tsv.gz'].decode()), delimiter='\t'))
    graph = {r['function']: {'callees': list(filter(None, r['callees'].split(',')))} for r in functions}
    masks, _ = reachability(graph, roots)
    # The saved ranking supplies the frozen image population, not expected
    # counts for a later WK graph. Recompute those counts with M2's tool;
    # its independent traversal below checks the graph actually being ranked.
    assert len(graph) == len(functions)
    assert core <= set(roots)
    core_mask = sum(1 << i for i, name in enumerate(roots) if name in core)
    owners = defaultdict(set)
    sites = defaultdict(int)
    reasons = defaultdict(set)
    fields = json.loads(data['field-bindings.json.gz'])
    for row in fields['unresolved_calls']:
        # Use actual unresolved sites, rather than every reader of an open
        # field. Keep mixed field flows together; no cause is assigned to an
        # individual alternative that was not proved to be the blocking one.
        kind = 'field' if row['fields'] else 'value'
        name = ' | '.join(sorted(row['fields'])) if row['fields'] else row['function']
        key = (kind, name)
        owners[key].add(row['function'])
        sites[key] += 1
        reasons[key].update(row['unknown'])
    bindings = json.loads(data['static-bindings.json.gz'])
    for row in bindings['bindings']:
        if row['complete']:
            continue
        key = ('static', row['key'])
        owners[key].add(row['entry'])
        sites[key] = row['call_sites']
        reasons[key].update(row['unknown'])
        if row.get('nullable'):
            reasons[key].add('nullable_initialization')
    rows = []
    for (kind, name), members in owners.items():
        bits = 0
        for owner in members:
            bits |= masks.get(owner, 0)
        rows.append(dict(kind=kind, binding=name, core_roots=(bits & core_mask).bit_count(),
                         image_roots=bits.bit_count(), sites=sites[kind, name],
                         owners=len(members), unknown=';'.join(sorted(reasons[kind, name]))))
    rows.sort(key=lambda r: (-r['core_roots'], -r['image_roots'], r['kind'], r['binding']))
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    effect_rows = []
    if args.effects_csv:
        # These are source writers whose footprints still need attribution.
        # Their own reach is a work priority, not a count of roots newly
        # blocked: an unattributed write can affect bindings elsewhere too.
        writes = defaultdict(int)
        for site in fields['write_effects']['unattributed_write_sites']:
            writes[site['function'], site['reason']] += 1
        for (owner, reason), count in writes.items():
            bits = masks.get(owner, 0)
            effect_rows.append(dict(function=owner, reason=reason, writes=count,
                                    core_member=int(owner in core),
                                    core_reach=(bits & core_mask).bit_count(),
                                    image_reach=bits.bit_count()))
        effect_rows.sort(key=lambda r: (-r['core_reach'], -r['image_reach'],
                                       r['function'], r['reason']))
        args.effects_csv.parent.mkdir(parents=True, exist_ok=True)
        with args.effects_csv.open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=('function', 'reason', 'writes',
                                    'core_member', 'core_reach', 'image_reach'), lineterminator='\n')
            writer.writeheader()
            writer.writerows(effect_rows)
    # Independent source-graph traversal checks the existing M2 bitset join.
    samples = [r for r in ('_raw_spin_lock', 'schedule', '_printk', '__kmalloc_noprof') if r in roots]
    counts = brute(graph, samples)
    bits = [1 << roots.index(r) for r in samples]
    assert all(sum(bool(mask & bit) for bit in bits) == counts[name] for name, mask in masks.items())
    args.raw.mkdir(parents=True, exist_ok=True)
    summary = dict(wk_run=str(args.wk_run), m2_ranking=str(args.m2_ranking), core_csv=str(args.core_csv),
                   source_graph='functions.tsv.gz', graph_records=len(graph),
                   image_roots=len(roots), core_roots=len(core), open_groups=len(rows),
                   unresolved_sites=len(fields['unresolved_calls']),
                   incomplete_static_bindings=sum(not r['complete'] for r in bindings['bindings']),
                   unknown_writer_groups=len(effect_rows), top_unknown_writers=effect_rows[:15],
                   traversal_check_roots=samples, top_groups=rows[:15],
                   scope='Overlapping source dependencies, not new admissions or exclusive failure attribution.')
    (args.raw / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
