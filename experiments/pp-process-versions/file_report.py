#!/usr/bin/env python3
"""Extract actual file VMA policies, page sharing, COW and RT integration."""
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


def rows(root, name, header=False):
    return list((csv.DictReader if header else csv.reader)(io.StringIO(read(root, name))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    def write(name, data):
        with (args.out / (name + '.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out / (name + '.csv')).stat().st_size <= 1000000

    outcomes, phases, refusals, cow, sharing, lifetime, costs, integration = [], [], [], [], [], [], [], []
    versions = [[0, 1, 1, 0, 0], [1, 1, 0, 0, 1]]
    for arm in ['native', 'compiled']:
        root = args.run / arm
        for name in ['rt-control', 'control', 'shared', 'file', 'file-mount']:
            assert read(root, name + '.rc').strip() == '0'
        assert read(root, 'clock-before').strip() == read(root, 'clock-after').strip() == 'tsc'
        baseline = rows(root, 'cases.csv')
        assert next(r for r in baseline if r[0] == 'process-summary')[2:8] == ['2', '5', '20', '20', '360', '10']
        assert next(r for r in rows(root, 'shared.csv') if r[0] == 'shared-summary')[2:] == ['2', '2', '256', '4', '49152', '2', '0']
        data = rows(root, 'file-cases.csv')
        assert next(r for r in data if r[0] == 'process-summary')[1:] == [arm, '2', '5', '20', '20', '360', '10', '8' if arm == 'compiled' else '3', '0']
        workers = [r for r in data if r[0] == 'worker']
        actual = [r for r in data if r[0] == 'phase']
        assert len(workers) == 20 and len(actual) == 10
        groups = {g: {r[4] for r in workers if r[1:3] == ['0', str(g)]} for g in range(2)}
        assert all(len(ids) == 1 for ids in groups.values()) and groups[0] != groups[1]
        for group in range(2):
            for phase, version in enumerate(versions[group]):
                assert next(r for r in actual if r[1:3] == [str(group), str(phase)])[3:] == [str(version), str(group), '36', '1']
                selected = [r for r in workers if r[1] == str(phase) and r[4] in groups[group]]
                assert len(selected) == 2 and all(r[2] == str(version) and r[5:] == ['18', '12288'] for r in selected)
                forks = [r for r in data if r[0:2] == ['file-cow', str(phase)] and r[3] in groups[group]]
                assert len(forks) == 2 and all(r[2] == str(version) and r[4:] == ['4096', '1'] for r in forks)
                phases.append(dict(arm=arm, group=group, phase=phase, current_version=version, older_mapping_version=group,
                                   new_mapping_checks=36, old_mapping_checks=1, child_cow_checks=2))
            share = next(r for r in data if r[0:2] == ['file-shared', str(group)])
            assert share[2] in groups[group] and share[3:] == [str(group), '5', '61440', '1']
            sharing.append(dict(arm=arm, group=group, shared_vma_version=group, sharing_phases=5,
                                shared_bytes_checked=61440, last_child_policy_checks=1, passed=1))
        for row in [r for r in data if r[0] == 'file-cow']:
            cow.append(dict(arm=arm, phase=row[1], version=row[2], process_group=row[3], child_private_write_bytes=row[4], passed=row[5]))
        expected = [('missing-view', '-9'), ('unrelated-view', '-22'), ('partial-vma', '-22'),
                    ('already-bound', '-95'), ('anonymous-vma', '-95'), ('shmem-vma', '-95')]
        actual_refusals = [r for r in data if r[0] == 'file-refusal']
        assert [(r[1], r[2]) for r in actual_refusals] == expected and all(r[3] == '1' for r in actual_refusals)
        refusals.extend(dict(arm=arm, case=r[1], result=r[2], passed=1) for r in actual_refusals)
        assert [r for r in data if r[0] == 'file-backing'] == [['file-backing', 'private', '12288', '1'], ['file-backing', 'shared', '12288', '1']]
        loaded = [r for r in data if r[0] == 'loaded']
        if arm == 'compiled':
            assert len(loaded) == 2
            for version, name in enumerate(['deny', 'allow']):
                source = next(r for r in loaded if r[1] == name)
                assert source[3:] == [str(6 if version == 0 else 8), '2']
                for phase in ['mappings', 'child-mappings', 'retired']:
                    assert next(r for r in data if r[:4] == ['file-lifetime', str(version), source[2], phase])[4] == '1'
                    lifetime.append(dict(version=version, program_id=source[2], phase=phase, passed=1))
        samples = rows(root, 'file-costs.csv', True)
        for version in '01':
            selected = [r for r in samples if r['version'] == version]
            assert len(selected) == 1024
            assert all(int(r['calls']) == 1024 and int(r['sum']) == (0 if version == '1' else -22528) for r in selected)
            values = sorted(int(r['cycles']) * 1e6 / int(r['calls']) / int(r['tsc_khz']) for r in selected)
            costs.append(dict(arm=arm, version=version, windows=1024, calls_per_window=1024,
                              median_ns_per_call=statistics.median(values), p99_window_ns_per_call=values[math.ceil(.99 * len(values)) - 1],
                              max_window_ns_per_call=max(values), extra_version_selection_instructions=0,
                              scope='callback plus loop on real generic-file VMA; lock/lookup outside bracket'))
        journal = rows(root, 'rt-integration.csv', True)
        assert len(journal) == (20 if arm == 'compiled' else 2)
        assert all(r['checked'] == '1' and r['result'] == ('-22' if r['phase'].startswith('ordinary-vvar') else '0') for r in journal)
        integration.extend(dict(arm=arm, **r) for r in journal)
        outcomes.append(dict(arm=arm, busybox_groups=2, phases=5, new_private_mapping_checks=360, older_mapping_checks=10,
                             shared_final_child_policy_checks=2, cow_child_checks=20, cow_write_bytes=81920,
                             shared_alias_bytes_checked=122880, unique_shared_bytes=12288, backing_file_bytes_checked=24576,
                             binding_refusals=6, prior_policy_regression_checks=630, errors=0))
    root = args.run / 'compiled'
    programs = rows(root, 'rt-manager-programs.csv', True)
    assert [(r['program'], r['processed_instructions']) for r in programs] == [('manage', '176'), ('publish_view', '21')]
    journal = {r['phase']: r for r in rows(root, 'rt-integration.csv', True)}
    targets = rows(root, 'rt-source-exports.csv')
    assert len(targets) == 2 and targets[0][4] != targets[1][4]
    assert all(journal[phase]['target'] == targets[1][4] for phase in ['second-prefix-target', 'after-shared-views-target', 'after-file-views-target'])
    requests = []
    for path in sorted(root.glob('manager-*.csv.gz')):
        for row in rows(root, path.name[:-3]):
            assert row[1] == programs[1]['id'] and row[2] == '21'
            requests.append(dict(manager_id=row[1], processed_instructions=row[2], count=row[3], source_bytes=row[4],
                                 generation=row[5], result=row[6], published=int(row[6]) >= 0))
    assert len(requests) == 16 and sum(r['published'] for r in requests) == 6
    compatibility = json.loads(read(args.run, 'default-compatibility.json'))
    assert compatibility['unchanged'] and compatibility['bytes'] == 1104
    prefix = json.loads(read(args.run, 'call-prefix-comparison.json'))
    assert prefix['unchanged'] and prefix['before']['bytes'] == prefix['after']['bytes']
    write('call-path', [dict(caller='__split_vma', compared_prefix_bytes=len(bytes.fromhex(prefix['after']['bytes'])),
                             unchanged=1, extra_version_selection_instructions=0, scope=prefix['scope'])])
    for name, data in [('outcomes', outcomes), ('phases', phases), ('refusals', refusals), ('cow', cow), ('sharing', sharing),
                       ('lifetime', lifetime), ('costs', costs), ('rt-integration', integration), ('manager-programs', programs),
                       ('requests', requests), ('compatibility', [compatibility])]:
        write(name, data)
    attempts = [dict(raw='results/pp-file-image-20261016-01', stage='native link', result='duplicate header-local mmap_write_unlock; no execution'),
                dict(raw='results/pp-file-image-20261016-02', stage='native link', result='private diagnostic helper namespaced; image ready'),
                dict(raw='results/pp-file-views-20261016-01', stage='native and compiled KVM', result='all checks pass; file verifier/JIT output names still overlap earlier cohort'),
                dict(raw=str(args.run), stage='native and compiled KVM', result='all checks pass; file and earlier cohort outputs retained separately')]
    assert all(Path(r['raw']).exists() for r in attempts)
    write('attempts', attempts)


if __name__ == '__main__':
    main()
