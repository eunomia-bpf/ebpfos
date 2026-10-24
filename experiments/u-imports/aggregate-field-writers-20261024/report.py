"""Compare source writer observations while requiring unchanged authority."""
import collections
import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-aggregate-field-writers-20261024'
BASE = ROOT / 'results/u-stack-field-writers-20261024'


def data(path):
    return path.read_bytes() if path.exists() else gzip.decompress(Path(str(path) + '.gz').read_bytes())


def records(path):
    with (path.open() if path.exists() else gzip.open(str(path) + '.gz', 'rt')) as file:
        yield from csv.DictReader(file, delimiter='\t')


def keyed(path):
    return {(r['btf_id'], r['offset']): r for r in records(path)}


def main():
    output = []
    for suffix in ('.scalar', '.sites', '.pointers', '.hints.writers.tsv.arguments.tsv'):
        before, after = (data(folder / ('image' + suffix)) for folder in (BASE, RAW))
        assert before == after, suffix
        output.append(dict(kind='unchanged_authority_or_argument_output', source=suffix, count=len(after)))
    scalar_before, scalar_after = (keyed(p / 'image.hints.writers.tsv.fields.tsv') for p in (BASE, RAW))
    pointer_before, pointer_after = (keyed(p / 'image.nulls') for p in (BASE, RAW))
    assert set(scalar_before) <= set(scalar_after) and set(pointer_before) <= set(pointer_after)
    assert all(r['writer_graph_closed'] == r['read_promotion'] == '0' for r in scalar_after.values())
    assert all(r['candidate_nonnull'] == '0' and r['effective_nullable'] == '1' for r in pointer_after.values())
    for key, row in sorted(scalar_after.items()):
        old = scalar_before.get(key, {})
        assert old.get('unproved_value') != '1' or row['unproved_value'] == '1'
        for field in ('writes', 'initializers'):
            assert int(row[field]) >= int(old.get(field, '0'))
        if any(old.get(field) != row[field] for field in ('writes', 'initializers', 'maximum', 'unproved_value')):
            output.append(dict(kind='scalar_field_observation_delta', btf_id=key[0], type=row['type'], offset=key[1],
                               before=old.get('writes', '0'), after=row['writes'], maximum_before=old.get('maximum', ''),
                               maximum_after=row['maximum'], unproved_before=old.get('unproved_value', ''),
                               unproved_after=row['unproved_value'], message='writer graph open; read promotion 0'))
    for key, row in sorted(pointer_after.items()):
        old = pointer_before.get(key, {})
        for field in ('writes', 'initializers', 'nulls', 'maybe', 'nonnull_candidates', 'integer_addresses'):
            assert int(row[field]) >= int(old.get(field, '0'))
        if old.get('writes') != row['writes']:
            output.append(dict(kind='pointer_field_observation_delta', btf_id=key[0], type=row['type'], field=row['field'],
                               offset=key[1], before=old.get('writes', '0'), after=row['writes'],
                               message='NULL/origin/lifetime obligations remain; effective nullable 1'))
    by_function = collections.defaultdict(list)
    for row in records(RAW / 'image.hints.writers.tsv.effects.tsv'):
        if row['effect'] == 'source_aggregate_write':
            assert row['phase_obligation'] == '1' and row['read_promotion'] == '0'
            by_function[row['function']].append(row)
    for function, rows in sorted(by_function.items()):
        output.append(dict(kind='retained_source_aggregate_writes', function=function,
                           count=len({r['instruction'] for r in rows}), after=len(rows),
                           field_keys=';'.join(sorted({r['btf_id'] + ':' + r['offset'] + ':' + r['bytes'] for r in rows})),
                           message='source coordinates only; destination and phase unresolved'))
    qualifiers = []
    for folder in (BASE, RAW):
        qualifiers.append({(r['btf_id'], r['offset'], r['property']): r for r in records(folder / 'image.hints')})
    assert set(qualifiers[0]) == set(qualifiers[1])
    for key, row in sorted(qualifiers[1].items()):
        assert row['writer_graph_closed'] == row['read_promotion'] == '0'
        old = qualifiers[0][key]
        assert int(row['writes']) >= int(old['writes'])
        output.append(dict(kind='annotation_writer_obligations', btf_id=key[0], type=row['type'], field=row['field'], offset=key[1],
                           before=old['writes'], after=row['writes'], message=key[2] + '; read promotion 0'))
    frontier = list(csv.DictReader((BASE / 'retained-frontier.csv').open()))
    affected = [r for r in frontier if r['function'] in by_function]
    for row in affected:
        output.append(dict(kind='retained_stop_owner_with_new_writer_observations', function=row['function'],
                           stop_class=row['stop_class'], count=len(by_function[row['function']]),
                           verified_gain=0, linked_gain=0))
    for category, count in sorted(collections.Counter(r['stop_class'] for r in frontier).items()):
        output.append(dict(kind='retained_stop_class', stop_class=category, count=count,
                           after=sum(r['stop_class'] == category for r in affected), verified_gain=0, linked_gain=0,
                           message='after counts affected owners; no new whole-image KVM verdict'))
    controls = json.loads((RAW / 'controls/summary.json').read_text())
    assert len(controls) == 11 and sum(r['unchanged_tables'] for r in controls) == 66
    assert 'GENERATED_HINT_CONTROLS 20 unchanged tables 100' in (RAW / 'integrated.log').read_text()
    plan = json.loads((RAW / 'relink-plan.json').read_text())
    for arm in ('before', 'after'):
        prepared = json.loads((RAW / ('relink-' + arm) / 'preparation.json').read_text())
        assert len(prepared) == len(plan['indices']) and all(r['verification'] == 'ready' for r in prepared)
    for ident in plan['indices']:
        folders = [RAW / ('relink-' + arm) for arm in ('before', 'after')]
        assert gzip.decompress((folders[0] / 'load-objects' / f'{ident}.o.gz').read_bytes()) == gzip.decompress(
            (folders[1] / 'load-objects' / f'{ident}.o.gz').read_bytes())
        authority = Path('link') / str(ident) / 'field-authority.tsv.gz'
        assert all(not (p / authority).exists() and not (p / authority.with_suffix('')).exists() for p in folders)
        output.append(dict(kind='paired_host_relink', count=2, source=str(ident),
                           message='ready; identical load objects; fresh field authority absent; no KVM/runtime-link claim'))
    unknown_before = next(iter(scalar_before.values()))
    unknown_after = next(iter(scalar_after.values()))
    assert unknown_before['unknown_writers'] == unknown_after['unknown_writers']
    stats = dict(source_functions=20965, retained_write_footprints=sum(map(len, by_function.values())),
                 source_instructions=sum(len({r['instruction'] for r in rows}) for rows in by_function.values()),
                 affected_source_functions=len(by_function), retained_stop_owners=len(affected),
                 pointer_fields_before=len(pointer_before), pointer_fields_after=len(pointer_after),
                 scalar_fields_before=len(scalar_before), scalar_fields_after=len(scalar_after),
                 old_bounded_fields_now_unproved=sum(r['unproved_value'] == '0' and scalar_after[k]['unproved_value'] == '1'
                                                    for k, r in scalar_before.items()),
                 unknown_all_fields=int(unknown_after['unknown_writers']),
                 unknown_scalar_spans_before=int(unknown_before['unknown_scalar_spans']),
                 unknown_scalar_spans_after=int(unknown_after['unknown_scalar_spans']),
                 annotation_obligations=len(qualifiers[1]),
                 annotation_writer_counts_changed=sum(qualifiers[0][k]['writes'] != r['writes'] for k, r in qualifiers[1].items()),
                 source_controls=11, integrated_controls=20, unchanged_control_outputs=166,
                 paired_host_roots=len(plan['indices']), accepted_field_read_facts=0, new_KVM_runs=0,
                 verified_gain=0, linked_gain=0)
    for name, count in stats.items():
        output.append(dict(kind='check', message=name, count=count))
    columns = ['kind', 'function', 'btf_id', 'type', 'field', 'offset', 'before', 'after', 'count', 'field_keys',
               'maximum_before', 'maximum_after', 'unproved_before', 'unproved_after', 'stop_class',
               'verified_gain', 'linked_gain', 'message', 'source']
    path = Path(__file__).with_name('results.csv')
    with path.open('w') as file:
        writer = csv.DictWriter(file, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    assert path.stat().st_size <= 1_000_000
    (RAW / 'summary.json').write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, sort_keys=True))


if __name__ == '__main__':
    main()
