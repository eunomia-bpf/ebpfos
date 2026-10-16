#!/usr/bin/env python3
"""Extract address-dependent process policy checks and per-call window costs."""
import argparse
import csv
import math
from pathlib import Path
import statistics
import subprocess
import sys
from file_report import rows


def result(version, address):
    return -22 if version == 0 or (version == 2 and address % 65536) else 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--image-run', required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--late-views', action='store_true')
    a = p.parse_args()
    subprocess.run([sys.executable, str(Path(__file__).with_name('rebind_report.py')),
                    '--run', str(a.run), '--out', str(a.out), '--additional-views', '3',
                    '--image-run', a.image_run], check=True)
    outcomes, phases, costs, policies, lifetimes, programs = [], [], [], [], [], []
    versions = [[0, 0, 2, 0, 2, 1], [1, 2, 1, 2, 0, 2]] if a.late_views else [[0, 2, 0, 2, 1], [2, 0, 2, 1, 2]]
    phase_count = len(versions[0])
    length = 2097152
    for arm in ['native', 'compiled']:
        data = rows(a.run / arm, 'aligned.csv')
        assert next(r for r in data if r[0] == 'aligned-summary')[1:] == list(map(str, [arm, 2, 3, phase_count, 4*phase_count+4, 2*phase_count*length, 0]))
        workers = [r for r in data if r[0] == 'aligned-worker']
        assert len(workers) == 2 and all(r[2] == r[3] and r[4:] == ['2', '1'] for r in workers)
        assert len({r[3] for r in workers}) == 2
        measured = [r for r in data if r[0] == 'aligned-cost']
        decisions = [r for r in data if r[0] == 'aligned-policy']
        assert len(measured) == 512*phase_count and len(decisions) == 4*phase_count
        total, changes = 0, 0
        for group in range(2):
            vmas, previous = 3, versions[group][0]
            for phase, version in enumerate(versions[group]):
                changed = 0 if previous == version else vmas
                changes += previous != version
                selected = [r for r in decisions if r[1:3] == [str(group), str(phase)]]
                assert len(selected) == 2 and {int(r[4]) % 65536 for r in selected} == {0, 8192}
                for r in selected:
                    assert int(r[3]) == version and r[5:] == [str(result(version, int(r[4]))), '1']
                    policies.append(dict(arm=arm, group=group, phase=phase, version=version,
                                         address=r[4], request_bytes=65536, result=r[5], passed=1))
                    if int(r[5]) == 0:
                        vmas += 2
                observed = next(r for r in data if r[:3] == ['aligned-phase', str(group), str(phase)])
                assert list(map(int, observed[3:])) == [version, changed, vmas, length, 1]
                phases.append(dict(arm=arm, group=group, phase=phase, version=version,
                                   changed_vmas=changed, vmas_after_calls=vmas, shared_bytes_checked=length, errors=0))
                total += changed
                previous = version
                for kind in range(2):
                    samples = [r for r in measured if r[1:5] == list(map(str, [group, phase, version, kind]))]
                    assert len(samples) == 128 and {int(r[5]) for r in samples} == set(range(128))
        assert total == (79 if a.late_views else 48)
        for version in range(3):
            windows = 128*sum(group.count(version) for group in versions)
            for kind in range(2):
                selected = [r for r in measured if r[3:5] == [str(version), str(kind)]]
                assert len(selected) == windows
                for r in selected:
                    assert int(r[6]) % 65536 == (0 if kind else 4096)
                    assert int(r[7]) == 1024 and int(r[9]) == 1024*result(version, int(r[6]))
                values = sorted(int(r[8])*1e6/int(r[7])/int(r[10]) for r in selected)
                costs.append(dict(arm=arm, version=version, argument='aligned' if kind else 'unaligned',
                                  windows=windows, calls_per_window=1024, median_ns_per_call=statistics.median(values),
                                  p99_window_ns_per_call=values[math.ceil(.99*windows)-1], max_window_ns_per_call=max(values),
                                  extra_version_selection_instructions=0))
        if arm == 'compiled':
            for version in range(3):
                loaded = next(r for r in data if r[:2] == ['aligned-loaded', str(version)])
                assert int(loaded[4]) == 2
                programs.append(dict(version=version, program_id=loaded[2], processed_instructions=loaded[3], functions=loaded[4]))
                for stage in ['m', 'k']:
                    expected = int(stage == 'm' and version != 0)
                    assert next(r for r in data if r[:4] == ['aligned-lifetime', str(version), loaded[2], stage])[4:] == [str(expected), '1']
                    lifetimes.append(dict(version=version, program_id=loaded[2], stage=stage, alive=expected, passed=1))
            journal = {r['phase']: r for r in rows(a.run/arm, 'rt-integration.csv', True)}
            assert journal['after-aligned-views-target']['target'] == journal['second-prefix-target']['target']
        outcomes.append(dict(arm=arm, process_groups=2, versions=3, updates=changes, noops=2*phase_count-changes, changed_vmas=total,
                             policy_checks=4*phase_count+4, shared_alias_bytes_checked=2*phase_count*length, final_backing_bytes_checked=length,
                             prior_policy_checks=1130, errors=0))
    for name, data in [('aligned-outcomes', outcomes), ('aligned-phases', phases), ('aligned-costs', costs),
                       ('aligned-policies', policies), ('aligned-lifetime', lifetimes), ('aligned-programs', programs)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
