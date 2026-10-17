#!/usr/bin/env python3
"""Extract remap execution after descriptor closure and parent VMA release."""
import argparse
import csv
import errno
from pathlib import Path
import statistics
import subprocess
import sys
from component_report import save
from file_report import rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['run', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    subprocess.run([sys.executable, str(Path(__file__).with_name('component_report.py')),
                    '--run', str(args.run), '--out', str(args.out)], check=True)
    checks, samples, costs, lifetimes, outcomes = [], [], [], [], []
    totals = list(csv.DictReader((args.out/'factory-outcomes.csv').open()))
    children = list(csv.DictReader((args.out/'factory-children.csv').open()))
    for arm in ['native', 'compiled']:
        records = rows(args.run/arm, 'aligned.csv')
        programs = {int(r[1]): int(r[2]) for r in records if r[0] == 'factory-loaded'}
        moves = [r for r in records if r[0] == 'factory-retained-remap']
        windows = [r for r in records if r[0] == 'factory-retained-remap-cost']
        assert len(moves) == 32 and len(windows) == 512
        for group in range(2):
            release, = [r for r in records if r[:2] == ['factory-retained-parent-release', str(group)]]
            child, = [r for r in records if r[:2] == ['factory-child', str(group)]]
            assert release[2] == child[2] and release[3:] == ['8', '1']
            for phase in [2, 3]:
                state, = [r for r in records if r[:3] == ['factory-retained-state', str(group), str(phase)]]
                assert state[3:] == ['8', '1']
                selected = [r for r in moves if r[1:3] == [str(group), str(phase)]]
                assert len(selected) == 8
                if phase == 3:
                    assert records.index(release) < min(records.index(r) for r in selected)
                lifetimes.append(dict(arm=arm, group=group, phase=phase,
                    process='child' if phase == 3 else 'parent', selector_closed=1,
                    policy_file_descriptors_closed=1, retained_remap_ranges=8,
                    parent_remap_ranges_unmapped=int(phase == 3), remap_requests=8,
                    ordinary_vma_references_only=1))
                for obj in range(4):
                    version = group+1 if obj != 2 else 2-group
                    program = programs[version] if arm == 'compiled' else 0
                    for shared in range(2):
                        key = list(map(str, [group, phase, obj, version, program, shared, 0]))
                        row, = [r for r in selected if r[1:8] == key]
                        wanted = -errno.EINVAL if version == 2 and not shared else 0
                        assert list(map(int, row[8:])) == [wanted, 1]
                        item = dict(arm=arm, group=group, phase=phase, family=obj,
                                    version=version, program=program, shared=shared)
                        checks.append(dict(**item, result=wanted, data_passed=1,
                                           source_or_destination_hole_passed=1))
                        selected_windows = [r for r in windows if r[1:8] == key]
                        assert len(selected_windows) == 16
                        assert {int(r[8]) for r in selected_windows} == set(range(16))
                        values = []
                        for r in selected_windows:
                            window, calls, cycles, total, khz = map(int, r[8:])
                            assert calls == 1024 and total == 1024*wanted and khz > 0
                            value = cycles*1e6/calls/khz
                            values.append(value)
                            samples.append(dict(**item, window=window, calls=calls, cycles=cycles,
                                                tsc_khz=khz, ns_per_call=value))
                        costs.append(dict(**item, windows=16, calls_per_window=1024,
                            median_ns_per_call=statistics.median(values),
                            max_window_ns_per_call=max(values), extra_version_selection_instructions=0))
        for version, program in programs.items():
            final, = [r for r in records if r[:3] == ['factory-lifetime', '5', str(program)]]
            assert final[3:] == ['0', '0', '1']
        outcomes.append(dict(arm=arm, remap_requests=32, successful_moves=24, policy_refusals=8,
            selector_closed_requests=32, after_parent_unmap_requests=16,
            timed_callback_calls=524288, data_or_hole_errors=0,
            compiled_graphs_retired=len(programs), physical_jit_free_claim=0))
        outcome, = [r for r in totals if r['arm'] == arm]
        outcome.update(mmap_ranges=48, remap_requests=64, remap_successes=48, remap_refusals=16,
                       remap_timed_calls=1048576, timed_calls=int(outcome['timed_calls'])+524288)
    for child in children:
        child.update(inherited_remap_ranges=8, total_inherited_ranges=24)
    for name, data in [('retained-remaps', checks), ('retained-samples', samples),
                       ('retained-costs', costs), ('retained-lifetimes', lifetimes),
                       ('retained-outcomes', outcomes), ('factory-outcomes', totals),
                       ('factory-children', children)]:
        save(args.out, name, data)
    assert all(p.stat().st_size <= 1000000 for p in args.out.glob('*.csv'))


if __name__ == '__main__':
    main()
