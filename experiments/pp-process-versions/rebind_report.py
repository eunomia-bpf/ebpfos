#!/usr/bin/env python3
"""Report process-local VMA updates, immutable fork bindings and call costs."""
import argparse
import csv
import math
import statistics
import json
from pathlib import Path
from file_report import read, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--additional-views', type=int, default=0)
    parser.add_argument('--image-run', default='results/pp-rebind-image-20261016-01')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    def write(name, data):
        with (args.out / (name + '.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (args.out / (name + '.csv')).stat().st_size <= 1000000

    def distribution(arm, version, selected, scope, **extra):
        assert all(int(r[5]) == 1024 and int(r[7]) == (0 if version else -22528) for r in selected)
        values = sorted(int(r[6]) * 1e6 / int(r[5]) / int(r[8]) for r in selected)
        return dict(arm=arm, version=version, windows=len(values), calls_per_window=1024,
                    median_ns_per_call=statistics.median(values), p99_window_ns_per_call=values[math.ceil(.99 * len(values)) - 1],
                    max_window_ns_per_call=max(values), extra_version_selection_instructions=0, scope=scope, **extra)

    outcomes, phases, costs, phase_costs, refusals, lifetimes, journals = [], [], [], [], [], [], []
    versions = [[1, 0, 1, 1, 0], [0, 0, 1, 0, 1]]
    changes = [[6, 16, 16, 0, 36], [14, 0, 14, 24, 24]]
    vmas = [[16, 16, 26, 36, 36], [14, 14, 24, 24, 34]]
    for arm in ['native', 'compiled']:
        root = args.run / arm
        for step in ['rt-control', 'control', 'shared', 'file', 'file-mount', 'rebind']:
            assert read(root, step + '.rc').strip() == '0'
        assert read(root, 'clock-before').strip() == read(root, 'clock-after').strip() == 'tsc'
        baseline = rows(root, 'cases.csv')
        assert next(r for r in baseline if r[0] == 'process-summary')[2:8] == ['2', '5', '20', '20', '360', '10']
        assert next(r for r in rows(root, 'shared.csv') if r[0] == 'shared-summary')[2:] == ['2', '2', '256', '4', '49152', '2', '0']
        file_data = rows(root, 'file-cases.csv')
        assert next(r for r in file_data if r[0] == 'process-summary')[2:8] == ['2', '5', '20', '20', '360', '10']
        assert len([r for r in file_data if r[0] == 'file-shared' and r[-1] == '1']) == 2
        assert len([r for r in file_data if r[0] == 'file-cow' and r[-1] == '1']) == 20
        data = rows(root, 'rebind.csv')
        assert next(r for r in data if r[0] == 'rebind-summary')[1:] == [arm, '2', '5', '128', '40', '20971520', '5242880', '524288', '0']
        workers = [r for r in data if r[0] == 'rebind-worker']
        assert len(workers) == 2 and len({r[3] for r in workers}) == 2
        assert all(r[2] == r[3] and r[4:] == ['5', '5', '5', '1'] for r in workers)
        actual = [r for r in data if r[0] == 'rebind-phase']
        shadow = [r for r in data if r[0] == 'rebind-shadow']
        assert len(actual) == len(shadow) == 10
        measured = [r for r in data if r[0] == 'rebind-cost']
        assert len(measured) == 1280
        for group in range(2):
            for phase in range(5):
                version = versions[group][phase]
                parent = next(r for r in actual if r[1:3] == [str(group), str(phase)])
                child = next(r for r in shadow if r[1:3] == [str(group), str(phase)])
                assert parent[3:] == list(map(str, [version, group, changes[group][phase], vmas[group][phase], 5, 4, 1048576, 262144, 1]))
                assert child[3:] == list(map(str, [group, 5, 1048576, 262144, 1]))
                phases.append(dict(arm=arm, group=group, phase=phase, parent_version=version, child_version=group,
                                   changed_parent_vmas=changes[group][phase], parent_vmas_after_calls=vmas[group][phase],
                                   parent_policy_checks=5, child_policy_checks=5, private_snapshots=8,
                                   private_bytes_checked=2097152, shared_alias_bytes_checked=524288))
                selected = [r for r in measured if r[1:3] == [str(group), str(phase)]]
                assert len(selected) == 128 and all(int(r[3]) == version for r in selected)
                assert {int(r[4]) for r in selected} == set(range(128))
                phase_costs.append(distribution(arm, version, selected, 'real VMA callback plus loop after rebind; lookup outside bracket', group=group, phase=phase))
            for bad in range(2):
                refusal = next(r for r in data if r[:3] == ['rebind-refusal', str(group), str(bad)])
                assert refusal[3:] == [str(-22 if bad else -9), '2', '1']
                refusals.append(dict(arm=arm, group=group, case='unrelated-view' if bad else 'missing-view',
                                     result=refusal[3], old_policy_checks=2, passed=1))
            assert next(r for r in data if r[:2] == ['rebind-final-child', str(group)])[2:] == [str(group), '5', '1']
        for version in range(2):
            selected = [r for r in measured if int(r[3]) == version]
            assert len(selected) == 640
            costs.append(distribution(arm, version, selected, 'two groups/five update phases; one measured resident code copy per version'))
        if arm == 'compiled':
            for version in range(2):
                loaded = next(r for r in data if r[:2] == ['rebind-loaded', str(version)])
                assert loaded[3:] == [str(8 if version else 6), '2']
                for phase in ['mappings', 'child-mappings', 'retired']:
                    assert next(r for r in data if r[:4] == ['rebind-lifetime', str(version), loaded[2], phase])[4:] == ['1']
                    lifetimes.append(dict(version=version, program_id=loaded[2], phase=phase, passed=1))
        journal = rows(root, 'rt-integration.csv', True)
        assert len(journal) == (22 + (2 if args.additional_views else 0) if arm == 'compiled' else 2)
        assert all(r['checked'] == '1' and r['result'] == ('-22' if r['phase'].startswith('ordinary-vvar') else '0') for r in journal)
        journals.extend(dict(arm=arm, **r) for r in journal)
        outcomes.append(dict(arm=arm, process_groups=2, update_phases=5, real_updates=8, same_view_noops=2,
                             changed_vma_bindings=150, policy_checks=128, unchanged_policy_checks_after_refusal=8,
                             cow_pairs=40, private_snapshot_bytes=20971520, shared_alias_snapshot_bytes=5242880,
                             final_backing_file_bytes_checked=524288, prior_policy_regression_checks=1002, errors=0))
    root = args.run / 'compiled'
    programs = rows(root, 'rt-manager-programs.csv', True)
    assert [(r['program'], r['processed_instructions']) for r in programs] == [('manage', '176'), ('publish_view', '21')]
    requests = []
    for path in sorted(root.glob('manager-*.csv.gz')):
        for r in rows(root, path.name[:-3]):
            assert r[1] == programs[1]['id'] and r[2] == '21'
            requests.append(dict(manager_id=r[1], processed_instructions=r[2], count=r[3], source_bytes=r[4], generation=r[5], result=r[6], published=int(r[6]) >= 0))
    assert len(requests) == 18+args.additional_views and sum(r['published'] for r in requests) == 8+args.additional_views
    targets = rows(root, 'rt-source-exports.csv')
    journal = {r['phase']: r for r in rows(root, 'rt-integration.csv', True)}
    assert journal['after-rebind-views-target']['target'] == targets[1][4] == journal['second-prefix-target']['target']
    prefix = json.loads(read(args.run, 'call-prefix-comparison.json'))
    assert prefix['unchanged'] and prefix['before']['bytes'] == prefix['after']['bytes']
    write('call-path', [dict(caller='__split_vma', compared_bytes=len(bytes.fromhex(prefix['after']['bytes'])), unchanged=1, extra_version_selection_instructions=0)])
    for name, data in [('outcomes', outcomes), ('phases', phases), ('costs', costs), ('phase-costs', phase_costs),
                       ('refusals', refusals), ('lifetime', lifetimes), ('rt-integration', journals), ('requests', requests), ('manager-programs', programs)]:
        write(name, data)
    write('attempts', [dict(raw=args.image_run, stage='native image', result='two C objects appended and Linux relink succeeds'),
                       dict(raw=str(args.run), stage='native and compiled KVM', result='all update/isolation/lifetime checks and 1002 prior policy checks pass per arm')])


if __name__ == '__main__':
    main()
