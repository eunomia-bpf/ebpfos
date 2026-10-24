#!/usr/bin/env python3
"""Read source write evidence and paired host links; grant no verifier fact."""
import collections
import csv
import gzip
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-field-arithmetic-20261024'
BEFORE = ROOT / 'results/u-array-field-annotations-20261024'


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


def main():
    output = []
    def add(kind, item, before='', after='', **details):
        output.append(dict(kind=kind, item=item, before=before, after=after, **details))
    for suffix in ('scalar', 'sites', 'pointers', 'nulls', 'hints',
                   'hints.writers.tsv.effects.tsv', 'hints.writers.tsv.arguments.tsv',
                   'hints.writers.tsv.unknown.tsv'):
        assert identical(BEFORE / ('image.' + suffix), RAW / ('image.' + suffix)), suffix
        add('unchanged_output', suffix, 1, 1,
            detail='byte-identical; field authority, call contracts and generated hints unchanged')
    changes = []
    for old, new in itertools.zip_longest(records(BEFORE / 'image.hints.writers.tsv'),
                                         records(RAW / 'image.hints.writers.tsv')):
        assert old and new
        if old == new:
            continue
        assert all(old[k] == new[k] for k in old if k not in ('maximum', 'evidence'))
        assert new['maximum'] and (not old['maximum'] or int(new['maximum']) < int(old['maximum']))
        assert new['read_promotion'] == '0'
        changes.append((old, new))
        add('writer_bound', 'unsigned_maximum', old['maximum'], new['maximum'],
            function=new['function'], instruction=new['instruction'], btf_id=new['btf_id'],
            type=new['type'], field=new['field'], offset=new['offset'],
            before_evidence=old['evidence'], evidence=new['evidence'], read_promotion=0)
    summaries = 0
    maximum_changes = 0
    for old, new in itertools.zip_longest(records(BEFORE / 'image.hints.writers.tsv.fields.tsv'),
                                         records(RAW / 'image.hints.writers.tsv.fields.tsv')):
        assert old and new
        assert new['unknown_writers'] == old['unknown_writers'] == '76011'
        assert new['unknown_scalar_spans'] == old['unknown_scalar_spans'] == '34625'
        assert new['writer_graph_closed'] == new['read_promotion'] == '0'
        if old != new:
            summaries += 1
            maximum_changes += old['maximum'] != new['maximum']
            add('field_summary', 'observed_writer_maximum', old['maximum'], new['maximum'],
                btf_id=new['btf_id'], type=new['type'], offset=new['offset'], read_promotion=0,
                detail=f"unproved_value {old['unproved_value']}->{new['unproved_value']}; "
                       f"source_guarded_writes {old['source_guarded_writes']}->{new['source_guarded_writes']}; graph open")
    changed_functions = {new['function'] for old, new in changes}
    for item, count in [('source_image_functions', 20965), ('changed_writer_observations', len(changes)),
                        ('changed_writer_functions', len(changed_functions)),
                        ('named_field_observations', sum(bool(new['field']) for old, new in changes)),
                        ('changed_field_summaries', summaries), ('changed_summary_maxima', maximum_changes)]:
        add('scope', item, after=count)
    assert changes
    assert json.loads((RAW / 'command.json').read_text())['rc'] == 0
    frontier = json.loads((RAW / 'retained-frontier.json').read_text())
    with (RAW / 'retained-frontier.csv').open() as source:
        cases = list(csv.DictReader(source))
    class_functions = collections.defaultdict(set)
    for row in cases:
        if row['function'] in changed_functions:
            class_functions[row['stop_class']].add(row['function'])
            add('saved_stop_owner', row['stop_class'], function=row['function'],
                id=row['id'], detail=row['message'] + '; writer evidence changed, stop not re-verified')
    for category, count in sorted(frontier['counts'].items()):
        add('saved_stop_class', category, before=count, affected_functions=len(class_functions[category]),
            verified_gain=0, linked_gain=0, detail='retained P frontier; no newly accepted read facts',
            source=frontier['source'])
    plan = json.loads((RAW / 'relink-plan.json').read_text())
    assert set(plan['selected']) == set().union(*class_functions.values())
    for arm in ('before', 'after'):
        rows = json.loads((RAW / ('relink-' + arm) / 'preparation.json').read_text())
        assert len(rows) == len(plan['selected'])
        assert all(row['verification'] == 'ready' for row in rows)
    for ident in plan['indices']:
        before, after = (RAW / ('relink-' + arm) for arm in ('before', 'after'))
        assert identical(before / 'load-objects' / f'{ident}.o.gz',
                         after / 'load-objects' / f'{ident}.o.gz')
        authority = Path('link') / str(ident) / 'field-authority.tsv.gz'
        assert not (before / authority).exists() and not (after / authority).exists()
        assert not (before / authority.with_suffix('')).exists() and not (after / authority.with_suffix('')).exists()
        add('paired_host_relink', 'load_object_identical', 1, 1, id=ident,
            detail='common linker; both preparations ready; fresh field authority absent; not a KVM admission or runtime link')
    add('check', 'host_relinks', 0, 2 * len(plan['indices']))
    log = (RAW / 'stored-controls.log').read_text()
    for expected in ('clamp_controls=21', 'arithmetic_controls=24',
                     'exhaustive_new_words=1184256', 'ARITHMETIC_OPERAND_PAIRS 65536'):
        assert expected in log
    integrated = json.loads((RAW / 'generated-final/summary.json').read_text())
    assert len(integrated) == 20 and all(row['unchanged_tables'] == 5 for row in integrated)
    for item, count in [('arithmetic_controls', 24), ('existing_clamp_controls', 21),
                        ('existing_stored_controls', 18), ('finite_arithmetic_operand_pairs', 65536),
                        ('existing_atomic_new_words', 1184256), ('integrated_field_cases', 20),
                        ('unchanged_integrated_tables', 100)]:
        add('check', item, after=count)
    for item in ('accepted_field_read_facts', 'new_KVM_runs', 'delivered_verified_gain', 'delivered_linked_gain'):
        add('delivered', item, 0, 0)
    add('retained_obligation', 'guarded_trap_effect', after=1,
        detail='initial integrated expectation corrected: bound 9 is writer evidence; trap leaves graph open')
    fields = ['kind', 'item', 'function', 'id', 'instruction', 'btf_id', 'type', 'field', 'offset',
              'before', 'after', 'before_evidence', 'evidence', 'affected_functions',
              'read_promotion', 'verified_gain', 'linked_gain', 'detail', 'source']
    path = Path(__file__).with_name('results.csv')
    with path.open('w') as target:
        writer = csv.DictWriter(target, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    assert path.stat().st_size <= 1_000_000
    print(json.dumps(dict(writer_observations=len(changes), functions=len(changed_functions),
                          field_summaries=summaries, summary_maxima=maximum_changes,
                          paired_relink_roots=len(plan['indices']), accepted_read_facts=0,
                          verified_gain=0, linked_gain=0), sort_keys=True))


if __name__ == '__main__':
    main()
