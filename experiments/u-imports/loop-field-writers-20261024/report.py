"""Reconcile source loop dependencies with the retained whole-image census."""
import collections
import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-loop-field-writers-20261024'
WRITERS = ROOT / 'results/u-stack-field-writers-20261024'


def records(path):
    with (path.open() if path.exists() else gzip.open(str(path) + '.gz', 'rt')) as file:
        yield from csv.DictReader(file, delimiter='\t')


def main():
    stops = json.loads((RAW / 'rows.json').read_text())
    conditions = list(records(RAW / 'conditions.tsv'))
    assert len(stops) == 105
    assert {r['function'] for r in stops} == {r['function'] for r in conditions}
    assert all(None not in r and r['read_promotion'] == '0' for r in conditions)
    output = [dict(kind='retained_loop_stop', id=r['id'], function=r['function'],
                   verifier_pc=r['verifier_instruction'], message=r['verifier_message']) for r in stops]
    names, readers = {}, collections.defaultdict(set)
    for row in conditions:
        kind = row['kind']
        # The shared cell matcher can return a bare scalar type. Such a cell
        # has no named struct field; keep it distinct from field candidates.
        if kind == 'condition_field' and not row['field']:
            kind = 'condition_scalar_cell'
        if row['kind'] == 'condition_field' and row['field']:
            key = row['btf_id'], row['offset']
            names[key] = row['type'], row['field']
            readers[key].add(row['function'])
        output.append(dict(kind='source_' + kind, function=row['function'], source_loop=row['loop'],
                           source_header=row['header'], depth=row['depth'], ir_sites=row['instruction'],
                           opcode=row['opcode'], in_loop=row['in_loop'], volatile=row['volatile'], atomic=row['atomic'],
                           btf_id=row['btf_id'], type=row['type'], field=row['field'], offset=row['offset'],
                           bytes=row['bytes'], unresolved_storage=row['unresolved_storage'], read_promotion=0))
    scalars = {(r['btf_id'], r['offset']): r for r in records(WRITERS / 'image.hints.writers.tsv.fields.tsv')
               if (r['btf_id'], r['offset']) in names}
    pointers = {(r['btf_id'], r['offset']): r for r in records(WRITERS / 'image.nulls')
                if (r['btf_id'], r['offset']) in names}
    for key, (type_name, field) in sorted(names.items()):
        row = scalars.get(key) or pointers.get(key)
        common = dict(btf_id=key[0], type=type_name, field=field, offset=key[1], count=len(readers[key]),
                      readers=';'.join(sorted(readers[key])), read_promotion=0)
        if not row:
            output.append(dict(common, kind='field_without_writer_summary', message='writer coverage remains unresolved'))
        elif key in scalars:
            assert row['writer_graph_closed'] == row['read_promotion'] == '0'
            output.append(dict(common, kind='whole_image_scalar_field', writes=row['writes'], initializers=row['initializers'],
                               maximum=row['maximum'], unproved_value=row['unproved_value'], unknown_writers=row['unknown_writers'],
                               unknown_scalar_spans=row['unknown_scalar_spans'],
                               message='stored-value evidence only; no ranking or retry-progress proof'))
        else:
            output.append(dict(common, kind='whole_image_pointer_field', writes=row['writes'], initializers=row['initializers'],
                               nulls=row['nulls'], maybe=row['maybe'], unknown_writers=row['unknown_writers'],
                               message='pointer origin, lifetime and graph topology remain obligations'))
    grouped = collections.defaultdict(list)
    counts = collections.Counter()
    for row in records(WRITERS / 'image.hints.writers.tsv'):
        key = row['btf_id'], row['offset']
        if key not in scalars:
            continue
        phase = 'initializer' if row['instruction'] == 'initializer' else 'write'
        counts[key, phase] += 1
        grouped[key, phase, row['function'], row['evidence'], row['maximum']].append(row['instruction'])
    for (key, phase, function, evidence, maximum), sites in sorted(grouped.items()):
        output.append(dict(kind='whole_image_' + phase + '_observations', function=function, btf_id=key[0], offset=key[1],
                           type=names[key][0], field=names[key][1], ir_sites=';'.join(sites), count=len(sites),
                           evidence=evidence, maximum=maximum, read_promotion=0))
    for key, row in scalars.items():
        assert counts[key, 'write'] == int(row['writes']), (key, counts[key, 'write'], row['writes'])
        assert counts[key, 'initializer'] == int(row['initializers']), (key, counts[key, 'initializer'], row['initializers'])
    for row in records(WRITERS / 'image.hints'):
        assert row['writer_graph_closed'] == row['read_promotion'] == '0'
        output.append(dict(kind='retained_annotation_obligation', btf_id=row['btf_id'], type=row['type'], field=row['field'],
                           offset=row['offset'], evidence=row['evidence'], message=row['property'] + ':' + row['obligation'],
                           writes=row['writes'], unknown_writers=row['unknown_writers'], read_promotion=0))
    plan = json.loads((RAW / 'relink-plan.json').read_text())
    for arm in ('before', 'after'):
        prepared = json.loads((RAW / ('relink-' + arm) / 'preparation.json').read_text())
        assert len(prepared) == len(plan['indices']) and all(r['verification'] == 'ready' for r in prepared)
    for ident in plan['indices']:
        folders = [RAW / ('relink-' + arm) for arm in ('before', 'after')]
        assert gzip.decompress((folders[0] / 'load-objects' / f'{ident}.o.gz').read_bytes()) == gzip.decompress(
            (folders[1] / 'load-objects' / f'{ident}.o.gz').read_bytes())
        authority = Path('link') / str(ident) / 'field-authority.tsv.gz'
        assert all(not (folder / authority).exists() and not (folder / authority.with_suffix('')).exists() for folder in folders)
        output.append(dict(kind='paired_host_relink', id=ident, count=2,
                           message='ready; identical load objects; fresh field authority absent; no KVM or runtime-link claim'))
    controls = json.loads((RAW / 'controls/summary.json').read_text())
    assert controls['cases'] == 8 and controls['read_promotions'] == 0 and controls['input_unchanged']
    frontier = json.loads((WRITERS / 'retained-frontier.json').read_text())
    for kind, count in sorted(frontier['counts'].items()):
        output.append(dict(kind='retained_stop_class', message=kind, count=count, verified_gain=0, linked_gain=0))
    statistics = dict(source_functions=len(stops), source_loops=sum(r['kind'] == 'loop' for r in conditions),
                      functions_without_natural_loops=sum(r['kind'] == 'no_natural_loop' for r in conditions),
                      named_field_candidates=len(names), scalar_fields=len(scalars), pointer_fields=len(pointers),
                      fields_without_writer_summary=len(set(names) - set(scalars) - set(pointers)),
                      writer_observations=sum(counts.values()), writer_groups=len(grouped), controls=controls['cases'],
                      source_writer_maxima=sum(r['unproved_value'] == '0' for r in scalars.values()),
                      paired_host_roots=len(plan['indices']), accepted_read_facts=0, new_KVM_runs=0, verified_gain=0, linked_gain=0)
    for kind, count in statistics.items():
        output.append(dict(kind='check', message=kind, count=count))
    columns = ['kind', 'id', 'function', 'verifier_pc', 'source_loop', 'source_header', 'depth', 'ir_sites', 'opcode',
               'in_loop', 'volatile', 'atomic', 'btf_id', 'type', 'field', 'offset', 'bytes', 'unresolved_storage',
               'count', 'readers', 'writes', 'initializers', 'maximum', 'unproved_value', 'nulls', 'maybe',
               'unknown_writers', 'unknown_scalar_spans', 'read_promotion', 'evidence', 'verified_gain', 'linked_gain', 'message']
    destination = Path(__file__).with_name('results.csv')
    with destination.open('w') as file:
        writer = csv.DictWriter(file, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    assert destination.stat().st_size <= 1_000_000
    (RAW / 'summary.json').write_text(json.dumps(statistics, indent=2))
    print(json.dumps(statistics, sort_keys=True))


if __name__ == '__main__':
    main()
