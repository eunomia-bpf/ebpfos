#!/usr/bin/env python3
"""Read the whole-source census and host links; accept no field read fact."""
import collections
import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-field-layout-candidates-20261024'
BEFORE = ROOT / 'results/u-field-initializers-20261024'
JOIN = ROOT / 'results/u-field-joins-20261024'


def opened(path, mode='rt'):
    if path.suffix == '.gz':
        return gzip.open(path, mode)
    return path.open(mode) if path.exists() else gzip.open(str(path) + '.gz', mode)


def records(path):
    with opened(path) as source:
        return list(csv.DictReader(source, delimiter='\t'))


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
    def add(kind, item, before='', after='', **detail):
        output.append(dict(kind=kind, item=item, before=before, after=after, **detail))
    for suffix in ('scalar', 'sites', 'pointers', 'hints.writers.tsv.arguments.tsv'):
        assert identical(BEFORE / ('image.' + suffix), RAW / ('image.' + suffix)), suffix
        add('unchanged_output', suffix, 1, 1, detail='permission and argument contracts unchanged')
    assert json.loads((RAW / 'command.json').read_text())['rc'] == 0
    old_effects, effects = (records(p / 'image.hints.writers.tsv.effects.tsv') for p in (BEFORE, RAW))
    expected = [{**r, 'effect': 'source_aggregate_layout_candidate'} if r['effect'] == 'source_aggregate_write' else r for r in old_effects]
    assert expected == effects
    candidates = [r for r in effects if r['effect'] == 'source_aggregate_layout_candidate']
    assert all(r['whole_field'] == '0' and r['phase_obligation'] == '1' and r['read_promotion'] == '0' for r in candidates)
    sites = {(r['function'], r['instruction']) for r in candidates}
    functions = {r['function'] for r in candidates}
    for item, count in [('source_functions', 20965), ('retained_layout_candidates', len(candidates)),
                        ('candidate_write_instructions', len(sites)), ('candidate_writer_functions', len(functions))]:
        add('scope', item, after=count)
    old, new = (records(p / 'image.hints.writers.tsv') for p in (BEFORE, RAW))
    keys = tuple(old[0])
    old_counts, new_counts = (collections.Counter(tuple(r[k] for k in keys) for r in rows) for rows in (old, new))
    assert not new_counts - old_counts
    removed = [dict(zip(keys, row)) for row, count in (old_counts - new_counts).items() for _ in range(count)]
    assert all((r['function'], r['instruction']) in sites for r in removed)
    grouped = collections.Counter((r['btf_id'], r['type'], r['field'], r['offset']) for r in removed)
    for (btf, type_name, field, offset), count in sorted(grouped.items()):
        add('withdrawn_writer_attribution', 'layout_only', before=count, after=0,
            btf_id=btf, type=type_name, field=field, offset=offset, read_promotion=0)
    add('scope', 'withdrawn_scalar_writer_attributions', len(removed), 0)
    old_unknown, unknown = (records(p / 'image.hints.writers.tsv.unknown.tsv') for p in (BEFORE, RAW))
    def unknown_sites(rows):
        return collections.Counter((r['function'], r['instruction']) for r in rows if r['count_domain'] == 'all_fields')
    assert unknown_sites(old_unknown) == unknown_sites(unknown)
    add('retained_obligation', 'all_field_unknown_writers', sum(unknown_sites(old_unknown).values()), sum(unknown_sites(unknown).values()),
        detail='same source instructions; layout-only destinations remain unresolved')
    counts = {}
    for suffix, label in [('nulls', 'pointer_field_summaries'), ('hints.writers.tsv.fields.tsv', 'scalar_field_summaries')]:
        previous, current = (records(p / ('image.' + suffix)) for p in (BEFORE, RAW))
        if suffix == 'nulls':
            assert all(r['candidate_nonnull'] == '0' and r['effective_nullable'] == '1'
                       and int(r['unknown_writers']) > 0 for r in current)
        else:
            assert all(r['writer_graph_closed'] == r['read_promotion'] == '0' for r in current)
        counts[label] = [len(previous), len(current)]
        add('summary', label, len(previous), len(current), detail='remaining summaries are observations; all writer graphs open')
        if suffix != 'nulls':
            for column in ('unknown_writers', 'unknown_scalar_spans'):
                a, b = {r[column] for r in previous}, {r[column] for r in current}
                assert len(a) == len(b) == 1
                add('retained_obligation', column, next(iter(a)), next(iter(b)))
    previous, current = (records(p / 'image.hints') for p in (BEFORE, RAW))
    hint_key = lambda r: tuple((k, v) for k, v in r.items() if k not in ('writes', 'evidence'))
    assert [hint_key(r) for r in previous] == [hint_key(r) for r in current]
    assert all(r['read_promotion'] == '0' for r in current)
    add('annotation', 'retained_field_obligations', len(previous), len(current), read_promotion=0,
        detail='__rcu and __percpu are obligations; no inferred non-NULL, lifetime or CPU-instance fact')
    add('annotation', '__counted_by', 0, 0, detail='canonical configuration expands the annotation away; no count contract recovered')
    frontier = list(csv.DictReader((ROOT / 'results/u-stack-field-writers-20261024/retained-frontier.csv').open()))
    for r in frontier:
        if r['function'] in functions:
            add('affected_saved_owner', r['stop_class'], function=r['function'], id=r['id'],
                verified_gain=0, linked_gain=0, detail='its layout-only writes are no longer nominal field observations')
    for category, count in sorted(collections.Counter(r['stop_class'] for r in frontier).items()):
        affected = sum(r['stop_class'] == category and r['function'] in functions for r in frontier)
        add('saved_stop_class', category, before=count, affected_functions=affected, verified_gain=0, linked_gain=0,
            detail='retained whole-image stop census; no newly accepted field facts or admission rerun')
    join_changes = json.loads((JOIN / 'writer-delta.json').read_text())
    assert not json.loads((JOIN / 'affected-frontier.json').read_text())
    add('withdrawn_candidate', 'PHI_writer_bounds', after=len(join_changes),
        detail='36 writer functions,34 field coordinates; no affected stop owner; proposed code not installed')
    readers = json.loads((JOIN / 'reader-delta.json').read_text())
    assert len(readers) == 4 and len({r['function'] for r in readers}) == 3
    for r in readers:
        assert r['type'] == 'timespec64' and r['field'] == 'tv_nsec'
        add('withdrawn_reader_attribution', 'timestamp_layout_on_VMA', function=r['function'],
            instruction=r['ir_sites'], btf_id=r['btf_id'], type=r['type'], field=r['field'], offset=r['offset'],
            read_promotion=0, detail='optimized VMA end address; source is vma_pages, not a timestamp access')
    add('withdrawn_candidate', 'uncached_query_seconds', after=json.loads((JOIN / 'uncached/command.json').read_text())['seconds'],
        detail='stopped with SIGTERM after175s; cached diagnostic completed; neither proposal installed')
    controls = json.loads((RAW / 'controls/summary.json').read_text())
    existing = json.loads((RAW / 'generated/summary.json').read_text())
    assert len(controls) == 13 and len(existing) == 20
    assert all(r['unchanged_tables'] == 6 for r in controls)
    assert all(r['unchanged_tables'] == 5 for r in existing)
    add('check', 'new_controls', after=len(controls))
    add('check', 'existing_controls', after=len(existing))
    add('check', 'unchanged_control_outputs', after=6 * len(controls) + 5 * len(existing))
    plan = json.loads((RAW / 'relink-plan.json').read_text())
    assert len(plan['indices']) == 4
    for arm in ('before', 'after'):
        rows = json.loads((RAW / ('relink-' + arm) / 'preparation.json').read_text())
        assert len(rows) == 4 and all(r['verification'] == 'ready' for r in rows)
    for ident in plan['indices']:
        left, right = (RAW / ('relink-' + arm) for arm in ('before', 'after'))
        assert identical(left / 'load-objects' / f'{ident}.o.gz', right / 'load-objects' / f'{ident}.o.gz')
        for folder in (left, right):
            assert not (folder / 'link' / str(ident) / 'field-authority.tsv').exists()
            assert not (folder / 'link' / str(ident) / 'field-authority.tsv.gz').exists()
        add('paired_host_relink', 'load_object_identical', 1, 1, id=ident,
            detail='both ready; fresh field authority absent; no KVM admission or runtime activation')
    for item in ('accepted_field_read_facts', 'new_KVM_runs', 'delivered_verified_gain', 'delivered_linked_gain'):
        add('delivered', item, 0, 0)
    path = Path(__file__).with_name('results.csv')
    columns = ['kind', 'item', 'function', 'id', 'instruction', 'btf_id', 'type', 'field', 'offset', 'before', 'after',
               'affected_functions', 'read_promotion', 'verified_gain', 'linked_gain', 'detail']
    with path.open('w') as target:
        writer = csv.DictWriter(target, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    assert path.stat().st_size <= 1_000_000
    summary = dict(layout_candidates=len(candidates), instructions=len(sites), functions=len(functions),
                   removed_writer_rows=len(removed), removed_writer_fields=len(grouped), summaries=counts,
                   controls=33, unchanged_control_outputs=178, relink_roots=4, accepted_read_facts=0,
                   verified_gain=0, linked_gain=0, csv_bytes=path.stat().st_size)
    (RAW / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, sort_keys=True))


if __name__ == '__main__':
    main()
