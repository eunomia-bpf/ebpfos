#!/usr/bin/env python3
"""Rank saved SC group sites using M2's graph tool; no compiler/guest runs."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/m2-busybox-set'))
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from core import reachability
from native_dependencies import ebpf_callees


def read_csv(path, delimiter=','):
    opener = gzip.open if str(path).endswith('.gz') else open
    with opener(path, 'rt', newline='') as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def group_sites(sites, executed):
    groups = {}
    for site in sites:
        # The compiler reports these BTF field names, rather than source text.
        families = {field.rsplit('.', 1)[0] for field in site['fields']}
        if not families:
            families = {f"{site['kind']} without a BTF field"}
        for family in families:
            group = groups.setdefault(family, dict(functions=set(), executed=set(), sites=set()))
            group['functions'].add(site['function'])
            group['sites'].add((site['function'], site['instruction']))
            if site['function'] in executed:
                group['executed'].add(site['function'])
    return groups


def union_mask(names, masks):
    result = 0
    for name in names:
        result |= masks.get(name, 0)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('shapes', 'graph', 'verdicts', 'core', 'executed', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    shapes = json.loads(args.shapes.read_text())
    available = {row['function'] for row in shapes['functions'] if row['available']}
    if len(available) != shapes['group_size']:
        raise ValueError('the selected group contains missing source bodies')
    if not shapes['ir_operands_identical']:
        raise ValueError('source query modified operands')
    sites = shapes['calls']
    if any(row['function'] not in available for row in sites):
        raise ValueError('site outside the selected group')
    inventory = read_csv(args.graph, '\t')
    graph = {row['function']: dict(callees=ebpf_callees(row)) for row in inventory}
    originals = [json.loads(line)['function'] for line in gzip.open(args.verdicts, 'rt')]
    core = {row['function'] for row in read_csv(args.core) if row['image_function'] == '1'}
    executed = {row['function'] for row in read_csv(args.executed, '\t')}
    cohorts = dict(busybox=sorted(executed), core=sorted(core), image=originals)
    masks = {name: reachability(graph, roots)[0] for name, roots in cohorts.items()}
    groups = group_sites(sites, executed)
    ranked = []
    for family, group in groups.items():
        ranked.append(dict(group=family, functions=len(group['functions']),
            executed_functions=len(group['executed']), sites=len(group['sites']),
            **{name + '_roots': union_mask(group['functions'], value).bit_count()
               for name, value in masks.items()}, newly_admitted=0))
    ranked.sort(key=lambda row: (-row['executed_functions'], -row['core_roots'],
                                -row['image_roots'], -row['functions'], row['group']))
    with args.output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ranked[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(ranked)
    summary = dict(group_size=shapes['group_size'], call_sites=len(sites),
        executed_functions=len(available & executed),
        executed_sites=sum(row['function'] in executed for row in sites),
        immutable_sites=sum(bool(row.get('immutable')) for row in sites),
        field_families=len(groups),
        group_reach={name: union_mask(available, value).bit_count() for name, value in masks.items()},
        newly_admitted=0, scope='saved group data; no compiler or execution')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
