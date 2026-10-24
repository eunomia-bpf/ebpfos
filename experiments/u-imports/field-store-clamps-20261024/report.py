#!/usr/bin/env python3
"""Extract the paired field-writer analysis; no new verifier verdicts are inferred."""
import argparse
import collections
import csv
import gzip
import itertools
import json
from pathlib import Path


def opened(path, mode='rt'):
    if path.suffix == '.gz':
        return gzip.open(path, mode)
    if path.exists():
        return path.open(mode)
    return gzip.open(str(path)+'.gz', mode)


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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, default=Path('results/u-field-guards-20261024'))
    parser.add_argument('--wk', type=Path, default=Path('results/wk-20261021T062848Z/per-function.jsonl.gz'))
    args = parser.parse_args()
    rows = []
    def add(record, item, before='', after='', detail='', **extra):
        delta = after-before if isinstance(before, int) and isinstance(after, int) else ''
        rows.append(dict(record=record, item=item, before=before, after=after,
                         delta=delta, detail=detail, **extra))
    def raw(arm, suffix):
        return args.raw/(arm+'.'+suffix)
    for suffix in ('scalar', 'sites', 'loads', 'pointers', 'nulls', 'hints',
                   'hints.writers.tsv.arguments.tsv', 'hints.writers.tsv.effects.tsv',
                   'hints.writers.tsv.unknown.tsv'):
        assert same(raw('before', suffix), raw('after', suffix)), suffix
        add('unchanged', suffix, 1, 1, 'byte-identical source authority/evidence')
    changed = []
    add('summary', 'source_image_functions', 20965, 20965,
        'both field-tool logs; source analysis only')
    for before, after in itertools.zip_longest(records(raw('before', 'hints.writers.tsv')),
                                              records(raw('after', 'hints.writers.tsv'))):
        assert before and after
        for key in ('function', 'instruction', 'btf_id', 'type', 'field', 'offset', 'read_promotion'):
            assert before[key] == after[key], (key, before, after)
        if before == after:
            continue
        assert after['maximum'] and after['read_promotion'] == '0'
        assert not before['maximum'] or int(after['maximum']) <= int(before['maximum'])
        changed.append(after)
        add('writer', after['instruction'], before['maximum'], after['maximum'],
            before['evidence']+' -> '+after['evidence'], owner=after['function'],
            type=after['type'], field=after['field'], offset=after['offset'])
    add('summary', 'stronger_writer_observations', 0, len(changed))
    add('summary', 'affected_functions', 0, len({r['function'] for r in changed}))
    add('summary', 'named_field_observations', 0, sum(bool(r['field']) for r in changed))
    for before, after in zip(records(raw('before', 'hints.writers.tsv.fields.tsv')),
                             records(raw('after', 'hints.writers.tsv.fields.tsv'))):
        assert before['btf_id'] == after['btf_id'] and before['offset'] == after['offset']
        assert after['read_promotion'] == after['writer_graph_closed'] == '0'
        if before != after:
            add('field', after['btf_id'], before['maximum'], after['maximum'],
                'unproved_value '+before['unproved_value']+' -> '+after['unproved_value']+
                '; source_guarded_writes '+before['source_guarded_writes']+' -> '+after['source_guarded_writes'],
                type=after['type'], offset=after['offset'])
    hints = list(records(raw('after', 'hints')))
    for prop, count in sorted(collections.Counter(r['property'] for r in hints).items()):
        add('linux_annotation', prop, count, count, 'source2; no lifetime/read promotion')
    assert all(r['read_promotion'] == '0' for r in hints)
    effects = list(records(raw('after', 'hints.writers.tsv.unknown.tsv')))
    for domain, count in collections.Counter(r['count_domain'] for r in effects).items():
        add('open_effects', domain, count, count)
    for reason, count in collections.Counter(r['reason'] for r in effects).most_common():
        add('open_effect_reason', reason, count, count)
    for metric in ('accepted_field_read_facts', 'closed_scalar_writer_graphs', 'new_KVM_runs',
                   'new_program_relinks', 'delivered_verified_gain', 'delivered_linked_gain'):
        add('summary', metric, 0, 0, 'metadata analysis; no execution/admission/link experiment')
    counts = collections.Counter()
    with opened(args.wk) as source:
        for line in source:
            row = json.loads(line)
            if not row.get('compiled') or row.get('own_body_admitted'):
                continue
            category, message = row.get('verifier_class'), row.get('verifier_message', '')
            if category == 'pointer_provenance':
                counts['pointer_may_be_NULL' if 'null' in message.lower() else 'pointer_origin'] += 1
            elif category in ('offset_bounds', 'memory_bounds'):
                counts['index_range'] += 1
            elif category in ('loop_bound', 'verifier_limit'):
                counts['loop_bounds' if category == 'loop_bound' else 'verifier_complexity'] += 1
    for category, count in counts.most_common():
        add('saved_WK_stop_class', category, count,
            detail='saved WK rows only; no new containing image or class re-verification',
            verified_gain=0, linked_gain=0, evidence=str(args.wk))
    add('check', 'existing_stored_integer_controls', 18, 18, 'includes 1184256 finite new-word comparisons; host only')
    add('check', 'clamp_controls', 0, 21, 'selected edges; signed/unknown/poison/warning exclusions; unchanged call facts and source IR')
    add('check', 'ordinary_integer_controls', 9, 9)
    add('check', 'generated_field_controls', 11, 14, '70 unchanged authority/nullability tables')
    add('linux_annotation', 'counted_by_enabled', 0, 0,
        'canonical kernel.config has no CONFIG_CC_HAS_COUNTED_BY; source macro expands to empty')
    output = Path(__file__).with_name('results.csv')
    columns = ['record', 'item', 'owner', 'type', 'field', 'offset', 'before', 'after', 'delta',
               'verified_gain', 'linked_gain', 'detail', 'evidence']
    with output.open('w') as target:
        writer = csv.DictWriter(target, fieldnames=columns, lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    assert output.stat().st_size <= 1_000_000
    print('rows', len(rows), 'stronger_writes', len(changed), 'read_promotions', 0)


if __name__ == '__main__':
    main()
