#!/usr/bin/env python3
"""Check local field conditions against the complete recorded write census."""
import collections
import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-field-assertions-20261024'
CENSUS = ROOT / 'results/u-field-layout-candidates-20261024'


def opened(path, mode='rt'):
    if path.suffix == '.gz':
        return gzip.open(path, mode)
    return path.open(mode) if path.exists() else gzip.open(str(path) + '.gz', mode)


def rows(path):
    with opened(path) as source:
        yield from csv.DictReader(source, delimiter='\t')


def key(row):
    return row['btf_id'], row['offset']


def main():
    records = list(rows(RAW / 'assertions.tsv'))
    assert all(r['read_promotion'] == '0' for r in records)
    annotations = [r for r in records if r['kind'] == 'annotation']
    candidates = [r for r in records if r['kind'] == 'guard_field' and r['local_candidate'] == '1']
    cells = [r for r in records if r['kind'] == 'guard_cell']
    readers = [r for r in records if r['kind'] == 'reader_field']
    assert annotations and candidates
    hypotheses = {(r['btf_id'], r['offset'], r['property']): r for r in candidates}
    fields = {key(r) for r in candidates}
    assert all(key(r) in fields for r in readers)
    writers = collections.defaultdict(list)
    for r in rows(CENSUS / 'image.hints.writers.tsv'):
        if key(r) in fields:
            writers[key(r)].append(r)
    scalars = {key(r): r for r in rows(CENSUS / 'image.hints.writers.tsv.fields.tsv') if key(r) in fields}
    pointers = {key(r): r for r in rows(CENSUS / 'image.nulls') if key(r) in fields}
    output = []
    def add(kind, item, count='', **details):
        output.append(dict(kind=kind, item=item, count=count, **details))
    for r in records:
        if r['kind'] != 'reader_field':
            add('source_' + r['kind'], r['source'], 1, function=r['function'], annotation=r['annotation'],
                guard=r['guard'], load=r['load'], btf_id=r['btf_id'], type=r['type'], field=r['field'],
                offset=r['offset'], property=r['property'], local_candidate=r['local_candidate'], read_promotion=0,
                detail='local source condition; neither universal field truth nor machine exception/lifetime proof')
    checks = []
    for (btf, offset, prop), candidate in sorted(hypotheses.items()):
        identity = dict(btf_id=btf, type=candidate['type'], field=candidate['field'], offset=offset, property=prop, read_promotion=0)
        if prop.startswith('unsigned_max='):
            maximum = int(prop.split('=')[1])
            counts = collections.Counter()
            for writer in writers[(btf, offset)]:
                status = ('unproved_value' if not writer['maximum'] else
                          'bound_within_candidate' if int(writer['maximum']) <= maximum else 'bound_not_sufficient')
                counts[status] += 1
                checks.append(dict(**writer, property=prop, status=status))
            for status, count in sorted(counts.items()):
                add('all_recorded_scalar_write_checks', status, count, **identity,
                    detail='includes every matching write/initializer record; a larger upper bound is not a concrete violation')
            summary = scalars.get((btf, offset))
            add('candidate_obligation', 'writer_proof_open' if summary else 'missing_writer_summary', len(writers[(btf, offset)]),
                unknown_writers=summary['unknown_writers'] if summary else 'unresolved',
                unknown_scalar_spans=summary['unknown_scalar_spans'] if summary else 'unresolved', **identity,
                detail='all external/erased/assembly writes, context, construction, publication and replacement still need proof')
            if summary:
                assert summary['writer_graph_closed'] == summary['read_promotion'] == '0'
        else:
            assert prop == 'nonnull'
            summary = pointers.get((btf, offset))
            for item in ('writes', 'initializers', 'nulls', 'maybe', 'nonnull_candidates'):
                add('all_recorded_pointer_write_summary', item, summary[item] if summary else '', **identity)
            add('candidate_obligation', 'writer_proof_open' if summary else 'missing_writer_summary',
                unknown_writers=summary['unknown_writers'] if summary else 'unresolved', **identity,
                detail='pointer census checks source writes; NULL construction/live-object writes prevent a universal non-NULL condition')
            if summary:
                assert summary['candidate_nonnull'] == '0' and summary['effective_nullable'] == '1'
    with (RAW / 'writer-checks.tsv').open('w') as target:
        columns = list(checks[0]) if checks else ['function', 'property', 'status']
        writer = csv.DictWriter(target, fieldnames=columns, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(checks)
    frontier = {r['function']: r for r in csv.DictReader((ROOT / 'results/u-stack-field-writers-20261024/retained-frontier.csv').open())}
    reader_functions = {r['function'] for r in readers}
    for r in readers:
        saved = frontier[r['function']]
        add('source_reader_association', saved['stop_class'], 1, function=r['function'], id=saved['id'], load=r['load'],
            btf_id=r['btf_id'], type=r['type'], field=r['field'], offset=r['offset'], read_promotion=0,
            detail='source field read in retained stop owner; not mapped to its rejected bytecode instruction')
    for category, count in sorted(collections.Counter(r['stop_class'] for r in frontier.values()).items()):
        affected = sum(frontier[n]['stop_class'] == category for n in reader_functions)
        add('retained_stop_class', category, count, associated_functions=affected, verified_gain=0, linked_gain=0,
            detail='retained whole-image cohort; no newly accepted field fact; admission was not rerun')
    hint_counts = collections.Counter(r['property'] for r in rows(CENSUS / 'image.hints'))
    for prop, count in sorted(hint_counts.items()):
        add('retained_annotation', prop, count, read_promotion=0)
    add('configured_annotation', 'BUG/WARN_table_records', 0, detail='CONFIG_BUG disabled; 568 source terminal UD2 sites decoded instead')
    add('configured_annotation', '__counted_by', 0, detail='canonical compiler configuration expands annotation away')
    add('scope', 'source_functions', 20965)
    add('scope', 'decoded_terminal_sites', len(annotations))
    add('scope', 'declaring_field_guard_observations', len(candidates))
    add('scope', 'distinct_field_property_candidates', len(hypotheses))
    add('scope', 'local_cell_observations_excluded_from_field_inference', len(cells))
    add('scope', 'all_recorded_scalar_write_checks', len(checks))
    add('scope', 'source_reader_functions', len(reader_functions))
    add('scope', 'source_reader_loads', len(readers))
    controls = json.loads((RAW / 'controls-nominal/summary.json').read_text())
    assert len(controls) == 23 and all(r['input_unchanged'] and r['read_promotion'] == 0 for r in controls)
    add('check', 'source_controls', len(controls), detail='WARN return, signed negatives, literal bytes, extra instructions/sections, erased and unrelated scalar cells')
    plan = json.loads((RAW / 'relink-plan.json').read_text())
    assert set(plan['selected']) <= reader_functions
    for arm in ('before', 'after'):
        preparation = json.loads((RAW / ('relink-' + arm) / 'preparation.json').read_text())
        assert len(preparation) == 4 and all(r['verification'] == 'ready' for r in preparation)
    for ident in plan['indices']:
        left, right = (RAW / ('relink-' + arm) for arm in ('before', 'after'))
        with opened(left / 'load-objects' / f'{ident}.o.gz', 'rb') as a, opened(right / 'load-objects' / f'{ident}.o.gz', 'rb') as b:
            assert a.read() == b.read()
        for folder in (left, right):
            assert not (folder / 'link' / str(ident) / 'field-authority.tsv').exists()
            assert not (folder / 'link' / str(ident) / 'field-authority.tsv.gz').exists()
        add('paired_host_relink', 'identical_load_object', 1, id=ident, detail='both ready; fresh field authority absent; no KVM/runtime activation')
    assert json.loads((RAW / 'query.json').read_text())['rc'] == 0
    for item in ('accepted_field_read_facts', 'new_KVM_runs', 'verified_gain', 'linked_gain'):
        add('delivered', item, 0)
    columns = ['kind', 'item', 'count', 'function', 'id', 'annotation', 'guard', 'load', 'btf_id', 'type', 'field', 'offset',
               'property', 'local_candidate', 'unknown_writers', 'unknown_scalar_spans', 'associated_functions',
               'read_promotion', 'verified_gain', 'linked_gain', 'detail']
    target = Path(__file__).with_name('results.csv')
    with target.open('w') as file:
        writer = csv.DictWriter(file, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    assert target.stat().st_size <= 1_000_000
    summary = dict(decoded_terminal_sites=len(annotations), field_guards=len(candidates), field_candidates=len(hypotheses),
                   cell_observations=len(cells), scalar_write_checks=len(checks), reader_functions=len(reader_functions),
                   reader_loads=len(readers), controls=len(controls), paired_host_relinks=4, accepted_field_read_facts=0,
                   verified_gain=0, linked_gain=0, csv_bytes=target.stat().st_size)
    (RAW / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, sort_keys=True))


if __name__ == '__main__':
    main()
