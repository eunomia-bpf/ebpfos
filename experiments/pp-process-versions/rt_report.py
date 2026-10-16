#!/usr/bin/env python3
"""Extract bounded RT/process-view integration and module regression evidence."""
import argparse
import csv
import gzip
import io
import json
import math
import statistics
from pathlib import Path


def read(root, name):
    return gzip.decompress((root / (name + '.gz')).read_bytes()).decode()


def records(root, name):
    return list(csv.reader(io.StringIO(read(root, name))))


def dictionaries(root, name):
    return list(csv.DictReader(io.StringIO(read(root, name))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--regression', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    def write(name, rows):
        with (args.out / name).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        assert (args.out / name).stat().st_size <= 1000000

    outcomes, phases, costs, operation_costs, lifetimes, integration = [], [], [], [], [], []
    versions = [[0, 1, 1, 0, 0], [1, 1, 0, 0, 1]]
    for arm in ['native', 'compiled']:
        root = args.run / arm
        for name in ['rt-control', 'control', 'shared']:
            assert read(root, name + '.rc').strip() == '0'
        assert read(root, 'clock-before').strip() == read(root, 'clock-after').strip() == 'tsc'
        rows = records(root, 'cases.csv')
        workers = [r for r in rows if r[0] == 'worker']
        actual = [r for r in rows if r[0] == 'phase']
        summary = next(r for r in rows if r[0] == 'process-summary')
        assert len(workers) == 20 and len(actual) == 10
        assert summary[1:] == [arm, '2', '5', '20', '20', '360', '10', '8' if arm == 'compiled' else '3', '0']
        groups = {g: {r[4] for r in workers if r[1:3] == ['0', str(g)]} for g in range(2)}
        assert all(len(ids) == 1 for ids in groups.values()) and groups[0] != groups[1]
        for group in range(2):
            for phase, version in enumerate(versions[group]):
                row = next(r for r in actual if r[1:3] == [str(group), str(phase)])
                assert row[3:] == [str(version), str(group), '36', '1']
                selected = [r for r in workers if r[1] == str(phase) and r[4] in groups[group]]
                assert len(selected) == 2 and all(r[2] == str(version) and r[5:] == ['18', '12288'] for r in selected)
                phases.append(dict(arm=arm, group=group, phase=phase, current_version=version,
                                   old_mapping_version=group, new_mapping_checks=36, old_mapping_checks=1))
        for version in '01':
            selected = [r for r in dictionaries(root, 'costs.csv') if r['version'] == version]
            assert len(selected) == 1024
            assert all(int(r['calls']) == 1024 and int(r['sum']) == (0 if version == '1' else -22528) for r in selected)
            values = sorted(int(r['cycles']) * 1e6 / int(r['calls']) / int(r['tsc_khz']) for r in selected)
            costs.append(dict(arm=arm, version=version, windows=1024, calls_per_window=1024,
                              median_ns_per_call=statistics.median(values),
                              p99_window_ns_per_call=values[math.ceil(.99 * len(values)) - 1],
                              max_window_ns_per_call=max(values), extra_version_selection_instructions=0,
                              scope='callback plus loop; view resolution before timed bracket'))
        shared = records(root, 'shared.csv')
        assert [r for r in shared if r[0] == 'shared-summary'] == [['shared-summary', arm, '2', '2', '256', '4', '49152', '2', '0']]
        for group in range(2):
            worker = next(r for r in shared if r[0:2] == ['shared-worker', str(group)])
            assert worker[2] == worker[3] and worker[4:] == ['128', '2', '24576', '1', '0']
        measured = [r for r in shared if r[0] == 'operation']
        assert len(measured) == 896
        for group in range(2):
            for version in range(2):
                for operation in ['create', 'map', 'split', 'unmap']:
                    selected = [r for r in measured if r[1:4] == [str(group), str(version), operation]]
                    if operation == 'create' and group != version:
                        assert not selected
                        continue
                    assert len(selected) == 64 and {int(r[4]) for r in selected} == set(range(64))
                    values = sorted(int(r[5]) for r in selected)
                    assert min(values) > 0
                    operation_costs.append(dict(arm=arm, group=group, object_version=version,
                                                operation=operation, samples=64, median_ns=statistics.median(values),
                                                p99_ns=values[math.ceil(.99 * len(values)) - 1], max_ns=max(values),
                                                scope='CLOCK_MONOTONIC_RAW userspace syscall bracket; inherited shared files'))
        if arm == 'compiled':
            for version in range(2):
                loaded = next(r for r in shared if r[0:2] == ['shared-loaded', str(version)])
                assert loaded[3:] == [str(6 if version == 0 else 8), '2']
                for phase in ['mappings', 'child-mappings', 'retired']:
                    entry = next(r for r in shared if r[0:4] == ['shared-lifetime', str(version), loaded[2], phase])
                    assert entry[4] == '1'
                    lifetimes.append(dict(version=version, program_id=loaded[2], phase=phase, passed=1))
        journal = dictionaries(root, 'rt-integration.csv')
        assert len(journal) == (18 if arm == 'compiled' else 2)
        assert all(r['checked'] == '1' for r in journal)
        for row in journal:
            assert row['result'] == ('-22' if row['phase'].startswith('ordinary-vvar') else '0')
            integration.append(dict(arm=arm, **row))
        outcomes.append(dict(arm=arm, busybox_groups=2, phases=5, evolution_checks=370,
                             sharing_checks=260, shared_alias_bytes_checked=49152, unique_shared_bytes=24576,
                             syscall_cost_samples=896, ordinary_vvar_denials=2, cold_refusals=int(summary[8]),
                             transport='pipes and inherited files', errors=0))

    root = args.run / 'compiled'
    exports = records(root, 'rt-source-exports.csv')
    assert len(exports) == 2 and len({r[1] for r in exports}) == len({r[4] for r in exports}) == 2
    assert all(r[2:4] == ['6', '5'] for r in exports)
    journal = {r['phase']: r for r in dictionaries(root, 'rt-integration.csv')}
    for index, phases_at_target in enumerate([['active-prefix-target', 'after-process-views-target'],
                                             ['second-prefix-target', 'after-shared-views-target']]):
        assert all(journal[phase]['target'] == exports[index][4] for phase in phases_at_target)
    programs = dictionaries(root, 'rt-manager-programs.csv')
    assert [(r['program'], r['processed_instructions'], r['functions']) for r in programs] == [('manage', '176', '1'), ('publish_view', '21', '1')]
    requests = []
    for path in sorted(root.glob('manager-*.csv.gz')):
        for row in records(root, path.name[:-3]):
            assert len(row) == 7 and row[2] == '21'
            requests.append(dict(journal=path.name, request=row[0], manager_id=row[1], processed_instructions=row[2],
                                 count=row[3], source_bytes=row[4], generation=row[5], result=row[6], published=int(row[6]) >= 0))
    assert len(requests) == 9 and {r['manager_id'] for r in requests} == {programs[1]['id']}
    assert sum(r['published'] for r in requests) == 4
    compatibility = json.loads(read(args.run, 'default-compatibility.json'))
    assert compatibility['unchanged'] and compatibility['bytes'] == 1104 and compatibility['instructions'] == 138
    write('compatibility.csv', [compatibility])
    independent = json.loads(read(args.run, 'independent-manager-build.log').splitlines()[0])
    assert independent['rc'] == 0
    write('manager-builds.csv', [dict(mode='pair', capacity=1, result=0, scope='combined manager verifies and executes in final KVM'),
                               dict(mode='independent', capacity=230, result=0, scope=independent['scope'])])
    for name, rows in [('outcomes', outcomes), ('phases', phases), ('costs', costs), ('operation-costs', operation_costs),
                       ('lifetime', lifetimes), ('rt-integration', integration), ('manager-programs', programs), ('requests', requests)]:
        write(name + '.csv', rows)

    # The older NET-enabled module carrier keeps its socket/SCM_RIGHTS path.
    root = args.regression / 'compiled'
    for name in ['owner', 'peer', 'module', 'control', 'shared', 'ownership', 'boundary',
                 'manager-controls', 'remove', 'peer-remove', 'owner-remove']:
        assert read(root, name + '.rc').strip() == '0'
    assert next(r for r in records(root, 'cases.csv') if r[0] == 'process-summary')[2:] == ['2', '5', '20', '20', '360', '10', '8', '0']
    assert next(r for r in records(root, 'shared.csv') if r[0] == 'shared-summary')[2:] == ['2', '2', '256', '4', '49152', '2', '0']
    controls = dictionaries(root, 'manager-controls.csv')
    assert [r['result'] for r in controls] == ['-13', '-22', '-22', '-22', '-22', '-22']
    assert all(r['published'] == '0' for r in controls)
    ownership = dictionaries(root, 'ownership.csv')
    assert [r['result'] for r in ownership] == ['-22', '-14', '0', '0']
    assert all(r['released_after_last_owner'] == '1' for r in ownership)
    boundaries = dictionaries(root, 'boundary.csv')
    for version in '01':
        selected = [r for r in boundaries if r['version'] == version]
        assert [r['case'] for r in selected] == ['producer-unloaded', 'consumer-unloaded', 'owner-held', 'consumer-reloaded', 'producer-reloaded', 'old-table-call', 'program-retired']
        assert [r['result'] for r in selected] == ['0', '0', '-11', '0', '0', '0', '0']
    write('regression.csv', [dict(raw=str(args.regression), arm='compiled', evolution_checks=370, sharing_checks=260,
                                 cold_refusals=8, ownership_controls=4, module_controls=14, manager_controls=6,
                                 transport='sockets and SCM_RIGHTS', errors=0)])
    for name, rows in [('regression-manager-controls', controls), ('regression-ownership', ownership), ('regression-boundaries', boundaries)]:
        write(name + '.csv', rows)
    attempts = []
    for prefix, descriptions in [
        ('pp-rt-image-20261016', [
            ('native compile', 'base SDK lacks BPF_TRACE_REPLACE; no execution'),
            ('native link preparation', 'initcall script doubles absolute archive path; no execution'),
            ('native link preparation', 'partial tool snapshot lacks btf_image.h; no execution'),
            ('native link', 'two appended native C objects and complete image; no eBPF image batch')]),
        ('pp-rt-combined-20261016', [
            ('BPF host compile', 'system UAPI include order requests unavailable gnu/stubs-32.h; no execution'),
            ('native KVM', 'CONFIG_NET=n socketpair failure; process controller rc17; no full workload credit'),
            ('native and compiled KVM', 'pipes and inherited files; 630 checks per arm pass'),
            ('native and compiled KVM', '630 checks per arm pass; actual RT program metadata also retained'),
            ('native and compiled KVM', '630 checks per arm pass; the same live RT manager publishes every view')])]:
        for number, (stage, result) in enumerate(descriptions, 1):
            raw = args.run.parent / (prefix + '-' + str(number).zfill(2))
            assert raw.exists()
            if number < (3 if prefix.endswith('combined-20261016') else 4):
                assert (raw / 'failure.log.gz').exists()
            attempts.append(dict(raw=str(raw), stage=stage, result=result))
    attempts.append(dict(raw=str(args.regression), stage='compiled KVM', result='630 checks plus ownership, module and manager refusal controls pass'))
    earlier = args.regression.with_name('pp-rt-regression-20261016-01')
    if earlier != args.regression:
        assert earlier.exists()
        attempts.append(dict(raw=str(earlier), stage='compiled KVM', result='earlier common-publisher regression passes all controls'))
    write('attempts.csv', attempts)


if __name__ == '__main__':
    main()
