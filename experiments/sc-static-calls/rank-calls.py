#!/usr/bin/env python3
"""Rank recorded call obligations using M2's existing SCC reachability code."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile
import types


def member(archive, name, binary=False):
    with tarfile.open(archive) as stream:
        value = stream.extractfile(name).read()
    return value if binary else json.loads(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--wk-run', type=Path)
    parser.add_argument('--bindings-archive', type=Path,
                        help='C++ lowering report containing key-to-entry identities')
    parser.add_argument('--core-archive', type=Path, default=Path('results/m2-core-20261007.tar.gz'))
    args = parser.parse_args()
    if args.wk_run and not args.bindings_archive:
        parser.error('--wk-run requires --bindings-archive')
    args.out.mkdir(parents=True, exist_ok=True)
    if not (args.out/'indirect-sites.json').exists():
        discovery = member('results/sc-indirect-20261007.tar.gz',
                           'sc-indirect-20261007/discovery.json')
        projection = {'calls': discovery['calls'],
                      'fields': [{k: v for k, v in r.items() if k != 'sources'}
                                 for r in discovery['fields']]}
        (args.out/'indirect-sites.json').write_text(json.dumps(projection)+'\n')
        del discovery, projection
    if not (args.out/'static-sites.json').exists():
        discovery = member('results/sc-registration-effects-20261007.tar.gz',
                           'sc-registration-effects-20261007/discovery.json')
        columns = {'key', 'trampoline', 'call_sites', 'known_targets', 'unknown',
                   'tracepoint', 'iterator', 'btf_prototype'}
        projection = {'bindings': [{k: v for k, v in r.items() if k in columns}
                                   for r in discovery['bindings']]}
        (args.out/'static-sites.json').write_text(json.dumps(projection)+'\n')
        del discovery, projection
    core_archive = args.core_archive
    core_prefix = core_archive.name.removesuffix('.tar.gz')+'/'
    graph_archive = Path('results/m2-linear-sha-round-20261007.tar.gz')
    core = types.ModuleType('m2_core')
    exec(compile(member(core_archive, core_prefix+'core.py', True),
                 core_prefix+'core.py', 'exec'), core.__dict__)
    graph, roots, graph_hash = core.read_graph(
        graph_archive, 'm2-linear-sha-round-20261007/compiled-census.json')
    if args.wk_run:
        data = gzip.decompress((args.wk_run/'functions.tsv.gz').read_bytes())
        records = list(csv.DictReader(io.StringIO(data.decode()), delimiter='\t'))
        graph = {r['function']: {'callees':list(filter(None,r['callees'].split(','))),
                  'indirect_sites':int(r['indirect'])} for r in records}
        graph_hash = hashlib.sha256(data).hexdigest()
    masks, _ = core.reachability(graph, roots)
    common = member(core_archive, core_prefix+'common-core.tsv', True).decode()
    core_roots = {r['function'] for r in csv.DictReader(common.splitlines(), delimiter='\t')
                  if r['image_function'] == '1'}
    core_mask = sum(1 << index for index, name in enumerate(roots) if name in core_roots)
    core_summary = member(core_archive, core_prefix+'summary.json')
    assert core_mask.bit_count() == core_summary['common_core']['image_functions']
    assert len(roots) == core_summary['image_functions']
    assert graph_hash == core_summary['compiled_graph_sha256']

    # These are projections of already recorded C++ discovery outputs; no new
    # census, IR copies, or independent closure measurement implementation.
    indirect = json.loads((args.out/'indirect-sites.json').read_text())
    static = json.loads((args.out/'static-sites.json').read_text())
    lowered = {}
    if args.bindings_archive:
        with tarfile.open(args.bindings_archive) as stream:
            reports = [r for r in stream.getnames()
                       if r.endswith('/static-bindings.json')]
            assert len(reports) == 1, reports
            lowered = {r['key']: r for r in json.load(stream.extractfile(reports[0]))['bindings']}
    fields = {(r['record'], r['member']): r for r in indirect['fields']}
    groups = {}

    def add(kind, identity, name, site, targets, unknown, closed):
        key = kind, identity
        row = groups.setdefault(key, {'kind': kind, 'binding': name, 'sites': [],
                                     'targets': set(), 'unknown': set(), 'closed': closed})
        row['sites'].append(site)
        row['targets'].update(targets)
        row['unknown'].update(unknown)
        row['closed'] &= closed

    for call in indirect['calls']:
        # Closed value flows whose source function has no unresolved calls in
        # M2's graph are no longer call barriers in this frozen graph.
        if not graph.get(call['function'], {}).get('indirect_sites', 0):
            continue
        if call['fields']:
            for field in call['fields']:
                identity = field['record'], field['member']
                info = fields[identity]
                add('indirect-field', identity, field['name'], call,
                    [t['function'] for t in info['targets']], info['unknown'], info['closed'])
        else:
            # Preserve an unrecovered source's actual location; never invent
            # a field or pool targets just because prototypes agree.
            value = call['value_flow']
            identity = value['operand']
            if ':argument:' not in identity:
                loads = [r for r in value['origins'] if r['kind'] == 'load']
                if len(loads) == 1 and loads[0]['base'].startswith('@'):
                    identity = f"{loads[0]['base']}+{loads[0]['byte_offset']}"
                else:
                    identity = f"{call['function']}:{call['instruction']}"
            add('indirect-value', identity, identity, call,
                [t['function'] for t in call['targets']], call['unknown'], call['closed'])
    for binding in static['bindings']:
        if args.wk_run:
            entry = lowered[binding['key']]
            if entry['complete']:
                continue
            # Static calls are direct edges to bound declarations. An owner's
            # indirect count says nothing about whether that binding is open.
            owners = {name for name, record in graph.items()
                      if entry['entry'] in record['callees']}
        else:
            owners = {site['function'] for site in binding['call_sites']}
        for site in binding['call_sites']:
            if site['function'] not in owners:
                continue
            add('static', binding['key'], binding['key'], site,
                [t['function'] for t in binding['known_targets']], binding['unknown'],
                not binding['unknown'])
        # Include generated owners present only in WK's prepared graph. The
        # graph records distinct edges, so it supplies no instruction count.
        recorded = {site['function'] for site in binding['call_sites']}
        for owner in owners-recorded:
            add('static', binding['key'], binding['key'], {'function': owner},
                entry['targets'], binding['unknown'], False)

    rows = []
    for row in groups.values():
        functions = sorted({site['function'] for site in row['sites']})
        bits = 0
        for name in functions:
            bits |= masks.get(name, 0)
        row['core_roots'] = (bits & core_mask).bit_count()
        row['image_roots'] = bits.bit_count()
        row['core_callers'] = len(set(functions) & core_roots)
        row['caller_functions'] = functions
        row['site_count'] = None if args.wk_run and row['kind'] == 'static' else len(row['sites'])
        row.pop('sites')
        row['caller_count'] = len(functions)
        row['target_count'] = len(row['targets'])
        row['targets'] = sorted(row['targets'])
        row['unknown'] = sorted(row['unknown'])
        rows.append(row)
    rows.sort(key=lambda r: (-r['core_roots'], -r['image_roots'], -(r['site_count'] or 0),
                             r['kind'], r['binding']))

    # Check membership independently on real roots, including shared cycles.
    samples = sorted(set(roots[::max(1, len(roots)//25)] +
                         ['_raw_spin_lock', 'schedule', '_printk', 'pipe_poll']))
    checked = 0
    for root in samples:
        reached = set(core.brute(graph, [root]))
        bit = 1 << roots.index(root)
        for row in rows:
            expected = bool(set(row['caller_functions']) & reached)
            actual = any(masks.get(name, 0) & bit for name in row['caller_functions'])
            assert expected == actual, (root, row['binding'])
            checked += 1
    (args.out/'ranked-bindings.json').write_text(json.dumps(rows, indent=2)+'\n')
    columns = ['kind', 'binding', 'core_roots', 'image_roots', 'core_callers', 'caller_count',
               'site_count', 'target_count', 'closed', 'unknown', 'caller_functions']
    with (args.out/'ranked-bindings.tsv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({key: ';'.join(row[key]) if isinstance(row[key], list) else row[key]
                             for key in columns})
    summary = {'image_roots': len(roots), 'core_roots': len(core_roots),
               'bindings': len(rows), 'membership_checks': checked,
               'graph_archive': str(graph_archive), 'graph_sha256': graph_hash,
               'wk_graph':str(args.wk_run/'functions.tsv.gz') if args.wk_run else None,
               'core_archive':str(core_archive),
               'indirect_archive': 'results/sc-indirect-20261007.tar.gz',
               'static_archive': 'results/sc-registration-effects-20261007.tar.gz',
               'bindings_archive': str(args.bindings_archive) if args.bindings_archive else None,
               'scope': 'Known paths to recorded unresolved sites, counting each root once; '
                        'not newly admitted functions. Frozen graph matches CORE.md. '
                        'Recorded locations precede recent lowering; owners without open calls '
                        'are excluded. Mixed open/closed indirect owners may still overcount sites. '
                        'Static owners come from actual edges to open bound entries; '
                        'their instruction counts are unavailable in the graph.',
               'top': rows[:20]}
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    for row in rows[:20]:
        print(row['core_roots'], row['image_roots'], row['site_count'],
              row['target_count'], row['kind'], row['binding'], flush=True)


if __name__ == '__main__':
    main()
