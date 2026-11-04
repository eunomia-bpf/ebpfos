#!/usr/bin/env python3
"""Reconcile retained stack writers; no source effect is a verifier fact."""
import collections
import csv
import gzip
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-stack-field-writers-20261024'
BEFORE = ROOT / 'results/u-field-arithmetic-20261024'


def opened(path, mode='rt'):
    if path.suffix == '.gz':
        return gzip.open(path, mode)
    return path.open(mode) if path.exists() else gzip.open(str(path) + '.gz', mode)


def records(path):
    with opened(path) as source:
        yield from csv.DictReader(source, delimiter='\t')


def identical(first, second):
    with opened(first, 'rb') as left, opened(second, 'rb') as right:
        while True:
            a, b = left.read(1 << 20), right.read(1 << 20)
            if a != b:
                return False
            if not a:
                return True


def multiset(path):
    return collections.Counter(tuple(row.items()) for row in records(path))


def main():
    output = []
    def add(kind, item, before='', after='', **details):
        output.append(dict(kind=kind, item=item, before=before, after=after, **details))
    for suffix in ('scalar', 'sites', 'pointers', 'hints.writers.tsv', 'hints.writers.tsv.arguments.tsv'):
        assert identical(BEFORE / ('image.' + suffix), RAW / ('image.' + suffix)), suffix
        add('unchanged_output', suffix, 1, 1, detail='byte-identical source authority, values or argument bounds')
    unknown_path = 'image.hints.writers.tsv.unknown.tsv'
    old_unknown, new_unknown = (multiset(root / unknown_path) for root in (BEFORE, RAW))
    assert not old_unknown - new_unknown
    additions = new_unknown - old_unknown
    stack = []
    for values, count in additions.items():
        row = dict(values)
        assert row['reason'] == 'stack_construction_write' and row['count_domain'] == 'all_fields'
        stack.extend([row] * count)
    counts = collections.Counter(row['function'] for row in stack)
    assert sum(counts.values()) == 11376 and len(counts) == 2886
    effect_path = 'image.hints.writers.tsv.effects.tsv'
    old_effects, new_effects = (multiset(root / effect_path) for root in (BEFORE, RAW))
    assert not old_effects - new_effects
    effects = []
    for values, count in (new_effects - old_effects).items():
        row = dict(values)
        assert row['effect'] == 'stack_construction_write'
        assert row['phase_obligation'] == '1' and row['read_promotion'] == '0'
        assert int(row['bytes']) > 0
        effects.extend([row] * count)
    assert collections.Counter((r['function'], r['instruction']) for r in effects) == collections.Counter(
        (r['function'], r['instruction']) for r in stack)
    for suffix in ('nulls', 'hints', 'hints.writers.tsv.fields.tsv'):
        pairs = 0
        for old, new in itertools.zip_longest(records(BEFORE / ('image.' + suffix)),
                                             records(RAW / ('image.' + suffix))):
            assert old and new
            assert old['unknown_writers'] == '76011' and new['unknown_writers'] == '87387'
            assert all(old[k] == new[k] for k in old if k != 'unknown_writers')
            pairs += 1
        add('metadata_readback', suffix, before=pairs, after=pairs,
            detail='only unresolved-writer count changes; no property or read fact strengthens')
    with (RAW / 'retained-frontier.csv').open() as source:
        cases = list(csv.DictReader(source))
    by_function = {row['function']: row for row in cases}
    affected = collections.Counter()
    for name, count in sorted(counts.items()):
        category = by_function.get(name, {}).get('stop_class', '')
        if category:
            affected[category] += 1
        add('retained_stack_writers', 'construction_phase', 0, count, function=name,
            stop_class=category, read_promotion=0)
    frontier = json.loads((RAW / 'retained-frontier.json').read_text())
    for category, count in sorted(frontier['counts'].items()):
        add('saved_stop_class', category, before=count, affected_functions=affected[category],
            verified_gain=0, linked_gain=0, source=frontier['source'],
            detail='retained P verdicts; writer-census correction, no new verifier fact')
    plan = json.loads((RAW / 'relink-plan.json').read_text())
    assert len(plan['indices']) == 4
    assert {by_function[name]['stop_class'] for name in plan['selected']} == {
        'pointer_may_be_NULL', 'index_range', 'pointer_origin', 'loop_bounds'}
    assert all(name in counts for name in plan['selected'])
    for arm in ('before', 'after'):
        rows = json.loads((RAW / ('relink-' + arm) / 'preparation.json').read_text())
        assert len(rows) == 4 and all(row['verification'] == 'ready' for row in rows)
    for ident in plan['indices']:
        before, after = (RAW / ('relink-' + arm) for arm in ('before', 'after'))
        assert identical(before / 'load-objects' / f'{ident}.o.gz', after / 'load-objects' / f'{ident}.o.gz')
        authority = Path('link') / str(ident) / 'field-authority.tsv.gz'
        for folder in (before, after):
            assert not (folder / authority).exists() and not (folder / authority.with_suffix('')).exists()
        add('paired_host_relink', str(ident), 1, 1,
            detail='ready; load objects byte-identical; fresh field authority absent; no KVM or runtime-link claim')
    controls = json.loads((RAW / 'controls/summary.json').read_text())
    assert len(controls) == 9
    assert sum(row['retained_stack_writers'] for row in controls) == 7
    assert sum(row['before_candidate'] and not row['after_candidate'] for row in controls) == 6
    for row in controls:
        add('control', row['case'], int(row['before_candidate']), int(row['after_candidate']),
            read_promotion=0, detail=f"retained stack writers {row['retained_stack_writers']}; five authority/value tables unchanged")
    integrated = json.loads((RAW / 'generated-controls/summary.json').read_text())
    assert len(integrated) == 20 and all(row['unchanged_tables'] == 5 for row in integrated)
    assert 'FIELD_WRITE_TABLE functions=20965' in (RAW / 'image.log').read_text()
    assert json.loads((RAW / 'command.json').read_text())['rc'] == 0
    for item, before, after in [('source_functions', 20965, 20965), ('all_field_obligations', 76011, 87387),
                                ('scalar_span_obligations', 34625, 34625), ('retained_stack_writes', 0, len(stack)),
                                ('stack_writer_functions', 0, len(counts)), ('Linux_qualifier_obligations', 253, 253),
                                ('stack_controls', 0, 9), ('unchanged_stack_control_tables', 0, 45),
                                ('existing_integrated_cases', 20, 20), ('unchanged_integrated_tables', 100, 100),
                                ('host_relinks', 0, 8), ('accepted_field_read_facts', 0, 0),
                                ('new_KVM_runs', 0, 0), ('delivered_verified_gain', 0, 0), ('delivered_linked_gain', 0, 0)]:
        add('summary', item, before, after)
    fields = ['kind', 'item', 'function', 'before', 'after', 'stop_class', 'affected_functions',
              'read_promotion', 'verified_gain', 'linked_gain', 'detail', 'source']
    path = Path(__file__).with_name('results.csv')
    with path.open('w') as target:
        writer = csv.DictWriter(target, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    assert path.stat().st_size <= 1_000_000
    print(json.dumps(dict(stack_writes=len(stack), functions=len(counts), affected_stop_owners=dict(affected),
                          host_relinks=8, accepted_read_facts=0, verified_gain=0, linked_gain=0), sort_keys=True))


if __name__ == '__main__':
    main()
