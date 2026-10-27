#!/usr/bin/env python3
"""Compare source-authority collectors on a class of saved terminal units.

Reconstruct both prepared/terminal unions, compare the before union with the
actual loader table, and retain all rows outside the selected class. This is
host metadata evidence; it starts no BPF compilation or verifier and grants no F row.
"""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scope_fields import FieldTables
from verdict_protocol import VerdictProtocols


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def write(path, rows):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


def fields(path, names):
    result = {name: set() for name in names}
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            if row['function'] in result:
                result[row['function']].add(tuple(int(row[k]) for k in ['btf_id', 'offset', 'size']))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'work', 'raw', 'report']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args(); config = json.loads(a.config.read_text())
    work, raw, report = a.work.resolve(), a.raw.resolve(), a.report.resolve()
    if work.is_relative_to('/workspaces'):
        p.error('scratch belongs on node disk')
    for folder in [work, raw, report]: folder.mkdir(parents=True, exist_ok=True)
    source = Path(config['source']); names = sorted(set(config['functions']))
    original = json.load(gzip.open(source/'terminal-field-authority.json.gz', 'rt'))
    receipts = {r['function']: r for r in original['units']}
    inventory = {r['function']: r for r in map(json.loads,
        gzip.open(source/'compilation-only.jsonl.gz', 'rt'))}
    unions = {arm: fields(Path(config['prepared_' + arm]), names) for arm in ['before', 'after']}
    actual = fields(Path(config['actual_before']), names)
    commands, records = [], []
    for name in names:
        row, receipt = inventory.get(name), receipts.get(name)
        if not row or not row['compiled'] or not receipt:
            records.append(dict(function=name, compiled=bool(row and row['compiled']),
                terminal_available=False, source_id=row['id'] if row else None,
                before_terminal_rows='', after_terminal_rows='', added_terminal_rows='',
                removed_terminal_rows='', same_scalar_facts='', same_site_facts=''))
            continue
        index = str(row['id']); folder = work/index; folder.mkdir(exist_ok=True)
        data = gzip.decompress((source/'units'/(index+'.bc.gz')).read_bytes())
        if hashlib.sha256(data).hexdigest() != receipt['terminal_ir_sha256']:
            raise ValueError('terminal input differs from original receipt: ' + name)
        unit = folder/'input.bc'; unit.write_bytes(data)
        (raw/('terminal-'+index+'.bc.gz')).write_bytes(gzip.compress(data, mtime=0))
        tables = {}
        for arm in ['before', 'after']:
            argv = [config['collector_' + arm], '--input', str(unit), '--btf', config['BTF'],
                '--table', str(folder/(arm+'.scalar.tsv')),
                '--report', str(folder/(arm+'.sites.tsv')),
                '--load-table', str(folder/(arm+'.fields.tsv'))]
            start = time.monotonic(); result = subprocess.run(argv, capture_output=True, text=True)
            commands.append(dict(function=name, arm=arm, argv=argv, rc=result.returncode,
                stdout=result.stdout, stderr=result.stderr, seconds=time.monotonic()-start))
            save(raw/'commands.json', commands); result.check_returncode()
            tables[arm] = fields(folder/(arm+'.fields.tsv'), [name])[name]
            unions[arm][name].update(tables[arm])
            for leaf in ['scalar', 'sites', 'fields']:
                (raw/('terminal-'+index+'-'+arm+'-'+leaf+'.tsv.gz')).write_bytes(
                    gzip.compress((folder/(arm+'.'+leaf+'.tsv')).read_bytes(), mtime=0))
        scalar = (folder/'before.scalar.tsv').read_bytes() == (folder/'after.scalar.tsv').read_bytes()
        sites = (folder/'before.sites.tsv').read_bytes() == (folder/'after.sites.tsv').read_bytes()
        if not scalar or not sites:
            raise ValueError('nominal comparison changed ordinary facts: ' + name)
        records.append(dict(function=name, compiled=True, terminal_available=True, source_id=row['id'],
            before_terminal_rows=len(tables['before']), after_terminal_rows=len(tables['after']),
            added_terminal_rows=len(tables['after']-tables['before']),
            removed_terminal_rows=len(tables['before']-tables['after']),
            same_scalar_facts=scalar, same_site_facts=sites))
        print(name, len(tables['before']), len(tables['after']), flush=True)
    comparison, changes = [], []
    for name in names:
        before, after = unions['before'][name], unions['after'][name]
        if before != actual[name]:
            raise ValueError('before prepared/terminal union differs from actual permissions: ' + name)
        if not before <= after:
            raise ValueError('positive nominal recovery withdraws authority: ' + name)
        comparison.append(dict(function=name, before_rows=len(before), after_rows=len(after),
            added_rows=len(after-before), removed_rows=len(before-after), before_matches_actual=True))
        changes.extend(dict(function=name, btf_id=t, offset=o, size=s)
                       for t, o, s in sorted(after-before))
    destination = work/'after.tsv'; before_count = after_count = 0
    opener = gzip.open if Path(config['actual_before']).suffix == '.gz' else open
    with opener(config['actual_before'], 'rt') as stream, destination.open('w') as output:
        reader = csv.DictReader(stream, delimiter='\t')
        writer = csv.writer(output, delimiter='\t', lineterminator='\n'); writer.writerow(reader.fieldnames)
        for row in reader:
            before_count += 1
            if row['function'] not in unions['after']:
                writer.writerow([row[k] for k in reader.fieldnames]); after_count += 1
        for name in names:
            for t, o, s in sorted(unions['after'][name]):
                writer.writerow([name, t, o, s]); after_count += 1
    (raw/'after.tsv.gz').write_bytes(gzip.compress(destination.read_bytes(), mtime=0))
    write(report/'F-terminal-units.csv', records); write(report/'F-terminal-class.csv', comparison)
    if changes: write(report/'F-terminal-added.csv', changes)
    summary = dict(class_functions=len(names), terminal_units=sum(r['terminal_available'] for r in records),
        before_common_rows=before_count, after_common_rows=after_count,
        added_rows=len(changes), removed_rows=0, new_KVM_runs=0, whole_terminal_replay=False)
    # A terminal declaration can already be present in the original load's
    # independent additional table. Compare the actual projected permissions
    # before deciding whether any verifier replay could measure this change.
    projections = {}
    for arm, common in [('before', Path(config['actual_before'])),
                        ('after', raw/'after.tsv.gz')]:
        folder = work/('bound-' + arm); folder.mkdir(exist_ok=True)
        (folder/'link').unlink(missing_ok=True)
        (folder/'field-authority.tsv.gz').unlink(missing_ok=True)
        (folder/'link').symlink_to((source/'link').resolve(), target_is_directory=True)
        (folder/'field-authority.tsv.gz').symlink_to(common.resolve())
        projections[arm] = FieldTables(folder), VerdictProtocols(folder, {})
    bound = []
    for name in names:
        row = inventory.get(name)
        obj = source/'load-objects'/(str(row['id'])+'.o.gz') if row else None
        if not row or not row['compiled'] or not obj.is_file():
            bound.append(dict(function=name, load_object_available=False,
                before_rows='', after_rows='', added_rows='', removed_rows='', identical_bytes=''))
            continue
        data = gzip.decompress(obj.read_bytes()); projected = {}
        for arm, (table, protocols) in projections.items():
            projected[arm] = table.compact(row['id'], data, protocols)
            if projected[arm] is None:
                raise ValueError('cannot preserve original projected permissions: ' + name)
            (raw/(name+'-'+arm+'-bound.tsv.gz')).write_bytes(gzip.compress(projected[arm], mtime=0))
        before, after = (set(projected[arm].splitlines()[1:]) for arm in ['before', 'after'])
        bound.append(dict(function=name, load_object_available=True,
            before_rows=len(before), after_rows=len(after), added_rows=len(after-before),
            removed_rows=len(before-after), identical_bytes=projected['before']==projected['after']))
    write(report/'F-bound-fields.csv', bound)
    if config.get('frozen_names'):
        frozen = json.loads(Path(config['frozen_names']).read_text())
        all_names = set().union(*map(set, frozen.values()))
        before = fields(Path(config['actual_before']), all_names)
        after = fields(raw/'after.tsv.gz', all_names)
        frozen_rows = [dict(list=label, names=len(selected),
            functions_with_added_rows=sum(bool(after[n]-before[n]) for n in selected),
            functions_with_lost_rows=sum(bool(before[n]-after[n]) for n in selected),
            added_rows=sum(len(after[n]-before[n]) for n in selected),
            removed_rows=sum(len(before[n]-after[n]) for n in selected),
            verifier_binding_replay=False) for label, selected in frozen.items()]
        write(report/'F-frozen-fields.csv', frozen_rows)
    summary['available_load_objects'] = sum(r['load_object_available'] for r in bound)
    summary['changed_bound_tables'] = sum(r['identical_bytes'] is False for r in bound)
    summary['changed_bound_row_sets'] = sum(bool(r['added_rows'] or r['removed_rows']) for r in bound)
    save(raw/'summary.json', summary); print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
