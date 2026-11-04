"""Compare initializer obligations without claiming new verifier admissions."""
import collections
import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/u-field-initializers-20261024'
BASE = ROOT / 'results/u-aggregate-field-writers-20261024'


def opened(path, binary=False):
    return path.open('rb' if binary else 'r') if path.exists() else gzip.open(str(path) + '.gz', 'rb' if binary else 'rt')


def records(path):
    with opened(path) as file:
        yield from csv.DictReader(file, delimiter='\t')


def same_content(before, after):
    size = 0
    with opened(before, True) as left, opened(after, True) as right:
        while True:
            a, b = left.read(1_048_576), right.read(1_048_576)
            assert a == b, after
            size += len(a)
            if not a:
                return size


def main():
    output = []
    for suffix in ('.scalar', '.sites', '.pointers', '.hints.writers.tsv.arguments.tsv',
                   '.hints.writers.tsv', '.hints.writers.tsv.effects.tsv'):
        size = same_content(BASE / ('image' + suffix), RAW / ('image' + suffix))
        output.append(dict(kind='unchanged_output', source=suffix, count=size))
    previous, current = (list(records(p / 'image.hints.writers.tsv.unknown.tsv')) for p in (BASE, RAW))
    old_counts, new_counts = (collections.Counter(tuple(sorted(r.items())) for r in rows) for rows in (previous, current))
    added, removed = new_counts - old_counts, old_counts - new_counts
    for kind, changes in [('added_initializer_obligation', added), ('replaced_initializer_obligation', removed)]:
        for key, count in sorted(changes.items()):
            row = dict(key)
            assert row['instruction'] == 'initializer' and row['count_domain'] == 'all_fields'
            output.append(dict(kind=kind, object=row['function'], message=row['reason'], count=count))
    # An existing unknown must remain represented when its reason changes.
    for key, count in removed.items():
        row = dict(key)
        assert row['reason'] == 'unbound_initializer_type'
        assert sum(value for entry, value in added.items() if dict(entry)['function'] == row['function']
                   and dict(entry)['reason'] == 'open_initializer_binding') >= count
    global_rows = list(records(RAW / 'eligible.tsv'))
    for row in global_rows:
        output.append(dict(kind='source_initializer_binding', object=row['global'], type=row['type'],
                           constant=row['constant'], has_initializer=row['has_initializer'],
                           unique_initializer=row['unique_initializer'], declaration_for_linker=row['declaration_for_linker'],
                           weak_for_linker=row['weak_for_linker'], interposable=row['interposable'],
                           externally_initialized=row['externally_initialized']))
    delta = sum(added.values()) - sum(removed.values())
    for suffix in ('.nulls', '.hints', '.hints.writers.tsv.fields.tsv'):
        before, after = (list(records(p / ('image' + suffix))) for p in (BASE, RAW))
        assert len(before) == len(after)
        for old, new in zip(before, after):
            old, new = dict(old), dict(new)
            assert int(new.pop('unknown_writers')) - int(old.pop('unknown_writers')) == delta
            assert old == new, (suffix, old, new)
        output.append(dict(kind='unchanged_value_facts_with_more_open_initializers', source=suffix, count=len(after), after=delta))
    controls = json.loads((RAW / 'controls/summary.json').read_text())
    assert len(controls) == 12 and sum(r['unchanged_outputs'] for r in controls) == 84
    assert 'GENERATED_HINT_CONTROLS 20 unchanged tables 100' in (RAW / 'integrated.log').read_text()
    for row in controls:
        output.append(dict(kind='initializer_control', object=row['case'], before=int(row['old_census_closed']),
                           after=int(row['new_census_closed']), count=row['added_obligations'], message='read promotion 0'))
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
        output.append(dict(kind='paired_host_relink', source=str(ident), count=2,
                           message='ready; identical load objects; fresh field authority absent; no KVM/runtime-link claim'))
    frontier = list(csv.DictReader((ROOT / 'results/u-stack-field-writers-20261024/retained-frontier.csv').open()))
    for category, count in sorted(collections.Counter(r['stop_class'] for r in frontier).items()):
        output.append(dict(kind='retained_stop_class', stop_class=category, count=count, verified_gain=0, linked_gain=0,
                           message='delivered gain; no new whole-image KVM measurement'))
    old_all = sum(r['count_domain'] == 'all_fields' for r in previous)
    new_all = sum(r['count_domain'] == 'all_fields' for r in current)
    stats = dict(source_functions=20965, missing_constant_initializers=sum(r['constant'] == '1' and r['has_initializer'] == '0' for r in global_rows),
                 open_initializer_bindings=sum(r['has_initializer'] == '1' for r in global_rows),
                 added_obligations=sum(added.values()), replaced_obligations=sum(removed.values()),
                 unknown_all_before=old_all, unknown_all_after=new_all, source_controls=12, integrated_controls=20,
                 unsupported_closed_censuses_withheld=sum(r['old_census_closed'] and not r['new_census_closed'] for r in controls),
                 unchanged_control_outputs=184, paired_host_roots=len(plan['indices']),
                 accepted_field_read_facts=0, new_KVM_runs=0, verified_gain=0, linked_gain=0)
    for name, count in stats.items():
        output.append(dict(kind='check', message=name, count=count))
    columns = ['kind', 'object', 'type', 'constant', 'has_initializer', 'unique_initializer', 'declaration_for_linker',
               'weak_for_linker', 'interposable', 'externally_initialized', 'before', 'after', 'count', 'stop_class',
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
