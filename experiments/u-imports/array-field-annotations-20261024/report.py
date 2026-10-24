#!/usr/bin/env python3
"""Compare generated field obligations; never infer a new verifier verdict."""
import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT/'results/u-array-field-annotations-20261024'
PRIOR = ROOT/'results/u-field-guards-20261024'
SWITCH = ROOT/'results/u-field-switches-20261024'


def opened(path, mode='rt'):
    if path.suffix == '.gz':
        return gzip.open(path, mode)
    return path.open(mode) if path.exists() else gzip.open(str(path)+'.gz', mode)


def records(path):
    with opened(path) as source:
        yield from csv.DictReader(source, delimiter='\t')


def same(first, second):
    with opened(first, 'rb') as left, opened(second, 'rb') as right:
        while True:
            a, b = left.read(1 << 20), right.read(1 << 20)
            if a != b:
                return False
            if not a:
                return True


def main():
    output = []
    def add(kind, item, before='', after='', detail='', **extra):
        output.append(dict(kind=kind, item=item, before=before, after=after, detail=detail, **extra))
    assert same(RAW/'before.tsv', PRIOR/'after.hints')
    assert same(RAW/'after.tsv', RAW/'image.hints')
    add('check', 'annotation_scan_matches_source_pass', 1, 1)
    for suffix in ('scalar', 'sites', 'pointers', 'nulls', 'hints.writers.tsv',
                   'hints.writers.tsv.fields.tsv', 'hints.writers.tsv.effects.tsv',
                   'hints.writers.tsv.arguments.tsv', 'hints.writers.tsv.unknown.tsv'):
        assert same(PRIOR/('after.'+suffix), RAW/('image.'+suffix)), suffix
        add('unchanged_output', suffix, 1, 1, 'byte-identical; no additional field permission, value bound or call contract')
    key = lambda r: (r['btf_id'], r['offset'], r['property'])
    before = {key(r): r for r in records(RAW/'before.tsv')}
    after = {key(r): r for r in records(RAW/'after.tsv')}
    assert all(after[k] == r for k, r in before.items())
    source = {(r['btf_id'], r['offset']): r for r in records(RAW/'image.nulls')}
    for k, row in after.items():
        assert row['read_promotion'] == row['writer_graph_closed'] == '0'
        if k in before:
            continue
        fact = source.get((row['btf_id'], row['offset']), {})
        add('new_array_obligation', row['property'], 0, 1,
            'element qualifier; no non-NULL, extent, CPU-instance or lifetime proof',
            btf_id=row['btf_id'], type=row['type'], field=row['field'], offset=row['offset'],
            observed_writes=row['writes'], initializers=fact.get('initializers', ''),
            null_values=fact.get('nulls', ''), integer_addresses=fact.get('integer_addresses', ''),
            unknown_writers=row['unknown_writers'], read_promotion=0)
    for prop in ('rcu', 'percpu'):
        add('annotation_count', prop, sum(r['property'] == prop for r in before.values()),
            sum(r['property'] == prop for r in after.values()))
    add('annotation_count', 'all_linux_qualifiers', len(before), len(after))
    add('scope', 'source_image_functions', 20965, 20965, 'source analysis only; no new whole-image admission batch')
    frontier = json.loads((RAW/'retained-frontier.json').read_text())
    for category, count in sorted(frontier['counts'].items()):
        add('saved_verifier_stop_class', category, count,
            detail='retained P body failures; not a fresh re-verification; no field-hint admissions delivered',
            verified_gain=0, linked_gain=0, evidence=frontier['source'])
    for item in ('accepted_read_facts', 'delivered_verified_gain', 'delivered_linked_gain',
                 'new_KVM_runs', 'new_relinks'):
        add('delivered', item, 0, 0, 'metadata only; executable inputs unchanged')
    assert same(PRIOR/'after.hints.writers.tsv', SWITCH/'after.hints.writers.tsv')
    add('withdrawn_candidate', 'switch_bound_changed_writers', 0, 0,
        'seven new syntax controls passed, but no applicable image write; product changes reverted')
    add('check', 'array_shape_controls', 0, 7,
        'fixed, nested and flexible arrays; repeated views; pointer-to-array and extra pointer excluded')
    add('check', 'integrated_field_cases', 14, 15, '75 unchanged authority/nullability tables')
    add('configuration', 'counted_by_enabled', 0, 0, 'absent from canonical kernel.config; macro expands to empty')
    columns = ['kind', 'item', 'btf_id', 'type', 'field', 'offset', 'before', 'after',
               'observed_writes', 'initializers', 'null_values', 'integer_addresses',
               'unknown_writers', 'read_promotion', 'verified_gain', 'linked_gain', 'detail', 'evidence']
    path = Path(__file__).with_name('results.csv')
    with path.open('w') as target:
        writer = csv.DictWriter(target, fieldnames=columns, lineterminator='\n')
        writer.writeheader(); writer.writerows(output)
    assert path.stat().st_size <= 1_000_000
    print('new_array_obligations', len(after)-len(before), 'unchanged_outputs', 9, 'read_promotions', 0)


if __name__ == '__main__':
    main()
