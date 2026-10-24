#!/usr/bin/env python3
"""Refute universal candidates with exact writes; preserve unknown obligations."""
import collections
import csv
import gzip
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-exact-field-writes-20261024'
BEFORE = ROOT / 'results/u-field-layout-candidates-20261024'
ASSERTIONS = ROOT / 'results/u-field-assertions-20261024'


def compare_write(row, maximum):
    exact = row['exact_value'] == '1'
    assert row['exact_value'] in ('0', '1') and (not exact or row['maximum'])
    if not row['maximum']:
        return 'unknown_new_value'
    if int(row['maximum']) <= maximum:
        return 'bounded_within_candidate'
    return 'exact_counterexample' if exact else 'upper_bound_not_sufficient'


def opened(path, mode='rt'):
    if path.suffix == '.gz':
        return gzip.open(path, mode)
    return path.open(mode) if path.exists() else gzip.open(str(path) + '.gz', mode)


def rows(path):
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


def main():
    output = []
    def add(kind, item, count='', **details):
        output.append(dict(kind=kind, item=item, count=count, **details))
    for suffix in ('scalar', 'sites', 'pointers', 'nulls', 'hints', 'hints.writers.tsv.fields.tsv',
                   'hints.writers.tsv.effects.tsv', 'hints.writers.tsv.unknown.tsv', 'hints.writers.tsv.arguments.tsv'):
        assert identical(BEFORE / ('image.' + suffix), RAW / ('image.' + suffix)), suffix
        add('unchanged_output', suffix, 1, detail='byte-identical; no new read fact, permission or argument contract')
    full = []
    for old, new in itertools.zip_longest(rows(BEFORE / 'image.hints.writers.tsv'), rows(RAW / 'image.hints.writers.tsv')):
        assert old and new and old == {k: v for k, v in new.items() if k != 'exact_value'}
        assert new['exact_value'] in ('0', '1') and (new['exact_value'] == '0' or new['maximum'])
        full.append(new)
    exact = [r for r in full if r['exact_value'] == '1']
    add('scope', 'all_recorded_scalar_writes_initializers', len(full))
    add('scope', 'source_functions', 20965)
    add('scope', 'known_exact_new_words', len(exact))
    add('scope', 'upper_bound_or_unknown_new_words', len(full) - len(exact))
    hypotheses = {(r['btf_id'], r['offset'], r['property']): r for r in rows(ASSERTIONS / 'assertions.tsv')
                  if r['kind'] == 'guard_field' and r['local_candidate'] == '1' and r['property'].startswith('unsigned_max=')}
    scalar = [r for r in full if any((r['btf_id'], r['offset']) == k[:2] for k in hypotheses)]
    counterexamples, checks = [], []
    rejected = set()
    for identity, candidate in sorted(hypotheses.items()):
        maximum = int(candidate['property'].split('=')[1])
        matching = [r for r in scalar if (r['btf_id'], r['offset']) == identity[:2]]
        counts = collections.Counter()
        for writer in matching:
            status = compare_write(writer, maximum)
            counts[status] += 1
            check = dict(**writer, property=candidate['property'], status=status)
            checks.append(check)
            if status == 'exact_counterexample':
                rejected.add(identity)
                counterexamples.append(check)
        for status, count in sorted(counts.items()):
            add('write_check', status, count, btf_id=identity[0], type=candidate['type'], field=candidate['field'],
                offset=identity[1], property=identity[2], read_promotion=0)
        add('candidate_result', 'refuted_by_exact_write' if identity in rejected else 'writer_proof_still_open', len(matching),
            btf_id=identity[0], type=candidate['type'], field=candidate['field'], offset=identity[1], property=identity[2],
            read_promotion=0, detail='a local BUG condition is not necessarily universal; all unknown/phase obligations retained')
    grouped = collections.defaultdict(list)
    for r in counterexamples:
        grouped[(r['btf_id'], r['offset'], r['property'], r['maximum'], r['evidence'])].append(r)
    for identity, matches in sorted(grouped.items()):
        first = sorted(matches, key=lambda r: (r['function'], r['instruction']))[0]
        add('counterexample_group', identity[4], len(matches), btf_id=identity[0], type=first['type'], field=first['field'],
            offset=identity[1], property=identity[2], stored_value=identity[3], function=first['function'], instruction=first['instruction'],
            read_promotion=0, detail='one representative of equal exact words; all checks retained in raw TSV')
    with (RAW / 'candidate-checks.tsv').open('w') as source:
        writer = csv.DictWriter(source, fieldnames=list(checks[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(checks)
    add('scope', 'scalar_candidate_conditions', len(hypotheses))
    add('scope', 'refuted_scalar_candidate_conditions', len(rejected))
    add('scope', 'exact_counterexample_observations', len(counterexamples))
    xarray = [r for r in counterexamples if r['btf_id'] == '59183']
    assert any(r['function'] == '@worker_pool_idr' and r['maximum'] == '33554436' for r in xarray)
    assert any(r['function'] == '@trace_event_ida' and r['maximum'] == '33554437' for r in xarray)
    readers = [r for r in rows(ASSERTIONS / 'assertions.tsv') if r['kind'] == 'reader_field']
    refuted_fields = {k[:2] for k in rejected}
    affected = {r['function'] for r in readers if (r['btf_id'], r['offset']) in refuted_fields}
    frontier = list(csv.DictReader((ROOT / 'results/u-stack-field-writers-20261024/retained-frontier.csv').open()))
    for category, count in sorted(collections.Counter(r['stop_class'] for r in frontier).items()):
        related = sum(r['stop_class'] == category and r['function'] in affected for r in frontier)
        add('retained_stop_class', category, count, associated_functions=related, verified_gain=0, linked_gain=0,
            detail='source associations only; no admission rerun and no accepted field facts')
    controls = json.loads((RAW / 'controls/summary.json').read_text())
    generated = json.loads((RAW / 'generated/summary.json').read_text())
    assert len(controls) == 17 and len(generated) == 20
    assert all(r['unchanged_outputs'] == 11 for r in controls)
    add('check', 'exact_word_controls', len(controls))
    add('check', 'existing_field_hint_controls', len(generated))
    add('check', 'unchanged_control_outputs', 11 * len(controls) + 5 * len(generated))
    plan = json.loads((RAW / 'relink-plan.json').read_text())
    assert set(plan['selected']) <= affected
    for arm in ('before', 'after'):
        preparation = json.loads((RAW / ('relink-' + arm) / 'preparation.json').read_text())
        assert len(preparation) == 4 and all(r['verification'] == 'ready' for r in preparation)
    for ident in plan['indices']:
        left, right = (RAW / ('relink-' + arm) for arm in ('before', 'after'))
        assert identical(left / 'load-objects' / f'{ident}.o.gz', right / 'load-objects' / f'{ident}.o.gz')
        for p in (left, right):
            assert not (p / 'link' / str(ident) / 'field-authority.tsv').exists()
            assert not (p / 'link' / str(ident) / 'field-authority.tsv.gz').exists()
        add('paired_host_relink', 'identical_load_object', 1, id=ident,
            detail='both ready; fresh field authority absent; no KVM admission or runtime activation')
    for item in ('accepted_field_read_facts', 'new_KVM_runs', 'delivered_verified_gain', 'delivered_linked_gain'):
        add('delivered', item, 0)
    target = Path(__file__).with_name('results.csv')
    columns = ['kind', 'item', 'count', 'function', 'id', 'instruction', 'btf_id', 'type', 'field', 'offset',
               'property', 'stored_value', 'associated_functions', 'read_promotion', 'verified_gain', 'linked_gain', 'detail']
    with target.open('w') as file:
        writer = csv.DictWriter(file, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    assert target.stat().st_size <= 1_000_000
    summary = dict(total_writer_observations=len(full), exact_words=len(exact), scalar_candidates=len(hypotheses),
                   refuted_candidates=len(rejected), counterexamples=len(counterexamples), xarray_counterexamples=len(xarray),
                   candidate_write_checks=len(checks), controls=37, unchanged_control_outputs=287, paired_host_relinks=4,
                   accepted_read_facts=0, verified_gain=0, linked_gain=0, csv_bytes=target.stat().st_size)
    (RAW / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, sort_keys=True))


if __name__ == '__main__':
    main()
