"""Join source annotation obligations, individual writes and retained stops."""
import collections
import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-annotated-field-writers-20261024'
BEFORE = ROOT / 'results/u-exact-field-writes-20261024'


def opened(path, mode='rt'):
    if path.suffix == '.gz':
        return gzip.open(path, mode)
    return path.open(mode) if path.exists() else gzip.open(str(path) + '.gz', mode)


def rows(path):
    with opened(path) as f:
        return list(csv.DictReader(f, delimiter='\t'))


def identical(left, right):
    with opened(left, 'rb') as a, opened(right, 'rb') as b:
        while True:
            x, y = a.read(1 << 20), b.read(1 << 20)
            if x != y:
                return False
            if not x:
                return True


def main():
    out = []
    def add(kind, item, count='', **details):
        out.append(dict(kind=kind, item=item, count=count, **details))
    for suffix in ('scalar', 'sites', 'pointers', 'nulls', 'hints.writers.tsv',
                   'hints.writers.tsv.fields.tsv', 'hints.writers.tsv.effects.tsv',
                   'hints.writers.tsv.unknown.tsv', 'hints.writers.tsv.arguments.tsv'):
        assert identical(BEFORE / ('image.' + suffix), RAW / ('image.' + suffix)), suffix
        add('unchanged_output', suffix, 1)
    old, hints = rows(BEFORE / 'image.hints'), rows(RAW / 'image.hints')
    assert len(old) == len(hints) == 253
    changed = []
    for a, b in zip(old, hints):
        assert {k: v for k, v in a.items() if k != 'field'} == {k: v for k, v in b.items() if k != 'field'}
        assert b['read_promotion'] == b['writer_graph_closed'] == '0'
        if a != b:
            changed.append(b)
            add('field_name_repair', a['field'] + ' -> ' + b['field'], 1, btf_id=b['btf_id'],
                type=b['type'], field=b['field'], offset=b['offset'], property=b['property'],
                read_promotion=0, detail='zero-size member shared the offset; properties/counts/permissions unchanged')
    assert len(changed) == 8
    add('scope', 'source_functions', 20965)
    for property, count in sorted(collections.Counter(r['property'] for r in hints).items()):
        add('annotation_obligations', property, count, read_promotion=0)
    loads, writes = rows(RAW / 'read-fields.tsv'), rows(RAW / 'write-fields.tsv')
    assert len(loads) == 27 and all(r['read_promotion'] == '0' for r in loads + writes)
    frontier = list(csv.DictReader((ROOT / 'results/u-stack-field-writers-20261024/retained-frontier.csv').open()))
    stops = {r['function']: r['stop_class'] for r in frontier}
    affected = {r['function'] for r in loads}
    assert len(affected) == 20
    annotation = {(r['btf_id'], r['offset']): r for r in hints}
    seen = {(r['btf_id'], r['offset']) for r in loads}
    assert len(seen) == 10 and seen <= annotation.keys()
    assert len({(r['function'], r['instruction'], r['btf_id'], r['offset']) for r in writes}) == len(writes)
    for r in loads:
        key = r['btf_id'], r['offset']
        add('source_reader', 'annotation_field_load', 1, **{k: r[k] for k in
            ('function', 'instruction', 'btf_id', 'type', 'field', 'offset', 'read_promotion')},
            property=annotation[key]['property'], stop_class=stops[r['function']],
            detail='source association; not mapped to rejected bytecode PC; instance/lifetime proof open')
    for r in writes:
        key = r['btf_id'], r['offset']
        assert key in annotation
        add('source_write', r['new_value'], 1, **{k: r[k] for k in
            ('function', 'instruction', 'btf_id', 'type', 'field', 'offset', 'conditional', 'read_promotion')},
            property=annotation[key]['property'], associated_functions=int(key in seen),
            detail='full pointer-cell write only; initialization/bulk/aliases/publication/replacement remain obligations')
    known = collections.Counter((r['btf_id'], r['offset']) for r in writes)
    bulk = [r for r in rows(RAW / 'image.hints.writers.tsv.effects.tsv')
            if r['effect'] == 'bulk_fill' and r['whole_field'] == '1'
            and (r['btf_id'], r['offset']) in annotation]
    assert len(bulk) == 14 and len(writes) == 185
    for r in bulk:
        key = r['btf_id'], r['offset']
        known[key] += 1
        a = annotation[key]
        add('source_bulk_write', 'fill_value_and_phase_need_proof', 1,
            function=r['function'], instruction=r['instruction'], btf_id=key[0], offset=key[1],
            type=a['type'], field=a['field'], property=a['property'], read_promotion=0,
            detail='existing whole-field effect, not a typed new pointer or closed writer graph')
    assert all(int(r['writes']) == known[(r['btf_id'], r['offset'])] for r in hints)
    add('scope', 'individual_pointer_write_records', len(writes))
    add('scope', 'whole_field_bulk_write_records', len(bulk))
    add('scope', 'all_annotation_writer_counts_reconciled', sum(known.values()),
        detail='every recorded write; all unknown/initialization/phase obligations retained')
    add('scope', 'annotated_fields_read_by_stop_functions', len(seen))
    add('scope', 'associated_stop_functions', len(affected))
    pointer = {(r['btf_id'], r['offset']): r for r in rows(RAW / 'image.nulls')}
    for key in sorted(seen):
        a, p = annotation[key], pointer[key]
        add('field_obligation', 'writer_initialization_and_phase_proof_open', p['writes'],
            btf_id=key[0], type=p['type'], field=p['field'], offset=key[1], property=a['property'],
            null_observations=p['nulls'], integer_addresses=p['integer_addresses'], read_promotion=0,
            detail='NULL/encoded values may be valid alternatives; annotation grants neither non-NULL nor lifetime')
    for category, count in sorted(collections.Counter(stops.values()).items()):
        add('retained_stop_class', category, count, associated_functions=sum(stops[n] == category for n in affected),
            verified_gain=0, linked_gain=0, detail='no accepted field read facts; no new admission run')
    assert json.loads((RAW / 'test-before.json').read_text())['rc'] == -6
    assert json.loads((RAW / 'test-after.json').read_text())['rc'] == 0
    controls = json.loads((RAW / 'controls/summary.json').read_text())
    generated = json.loads((RAW / 'generated/summary.json').read_text())
    assert len(controls) == 6 and all(r['input_unchanged'] for r in controls)
    assert len(generated) == 20
    add('check', 'field_name_regression_reproduced_then_passed', 1)
    add('check', 'flexible_member_name_preserved', 1)
    add('check', 'individual_write_and_origin_controls', len(controls))
    add('check', 'existing_generated_hint_controls', len(generated))
    plan = json.loads((RAW / 'relink-plan.json').read_text())
    assert len(plan['indices']) == 3 and set(plan['selected']) <= affected
    for arm in ('before', 'after'):
        prepared = json.loads((RAW / ('relink-' + arm) / 'preparation.json').read_text())
        assert len(prepared) == 3 and all(r['verification'] == 'ready' for r in prepared)
    for ident in plan['indices']:
        a, b = [RAW / ('relink-' + arm) for arm in ('before', 'after')]
        assert identical(a / 'load-objects' / f'{ident}.o.gz', b / 'load-objects' / f'{ident}.o.gz')
        assert all(not (p / 'link' / str(ident) / ('field-authority.tsv' + suffix)).exists()
                   for p in (a, b) for suffix in ('', '.gz'))
        add('paired_host_relink', 'ready_identical_load_objects', 1, id=ident,
            detail='fresh field authority absent; host diagnostic, no KVM/runtime activation')
    for item in ('accepted_field_read_facts', 'new_KVM_runs', 'delivered_verified_gain', 'delivered_linked_gain'):
        add('delivered', item, 0)
    columns = ['kind', 'item', 'count', 'function', 'id', 'instruction', 'btf_id', 'type', 'field', 'offset',
               'property', 'stop_class', 'conditional', 'associated_functions', 'null_observations',
               'integer_addresses', 'read_promotion', 'verified_gain', 'linked_gain', 'detail']
    target = Path(__file__).with_name('results.csv')
    with target.open('w') as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(out)
    assert target.stat().st_size <= 1_000_000
    summary = dict(corrected_names=8, annotation_obligations=253, source_reads=27,
                   associated_functions=20, associated_fields=10, pointer_write_records=len(writes),
                   bulk_write_records=len(bulk), host_relink_pairs=3, accepted_read_facts=0,
                   verified_gain=0, linked_gain=0, csv_bytes=target.stat().st_size)
    (RAW / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, sort_keys=True))


if __name__ == '__main__':
    main()
