#!/usr/bin/env python3
"""Extract failed component updates and both methods on old and new objects."""
import argparse
import csv
import errno
from pathlib import Path
import subprocess
import sys
from component_report import save
from file_report import rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['run', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    subprocess.run([sys.executable, str(Path(__file__).with_name('retained_report.py')),
                    '--run', str(args.run), '--out', str(args.out)], check=True)
    updates, objects, checks, outcomes = [], [], [], []
    totals = list(csv.DictReader((args.out/'factory-outcomes.csv').open()))
    for arm in ['native', 'compiled']:
        records = rows(args.run/arm, 'aligned.csv')
        assert ['factory-component-updates', '2'] in records
        programs = {int(r[1]): int(r[2]) for r in records if r[0] == 'factory-loaded'}
        tagged = {tag: [r for r in records if r[0] == 'factory-rollback-'+tag]
                  for tag in ['update', 'object', 'policy']}
        assert {tag: len(data) for tag, data in tagged.items()} == dict(update=8, object=16, policy=64)
        for group in range(2):
            for phase in [0, 1]:
                version = group+1 if phase == 0 else 2-group
                program = programs[version] if arm == 'compiled' else 0
                for flags in [0, 1]:
                    key = list(map(str, [group, phase, flags]))
                    update, = [r for r in tagged['update'] if r[1:4] == key]
                    assert list(map(int, update[4:])) == [version, program, -1, errno.ENOENT, 1, 1, 1]
                    item = dict(arm=arm, group=group, phase=phase, descriptor_flags=flags,
                                restored_version=version, program=program)
                    updates.append(dict(**item, result=-1, error=errno.ENOENT,
                        selector_fdinfo_unchanged=1, descriptor_flags_preserved=1,
                        descriptor_count_unchanged=1, candidate_first_export_present=1,
                        candidate_second_export_missing=1))
                    for role in [0, 1]:
                        object_key = key+[str(role)]
                        row, = [r for r in tagged['object'] if r[1:5] == object_key]
                        assert list(map(int, row[5:])) == [version, program, program]
                        objects.append(dict(**item, origin='new-after-rollback' if role else 'existing',
                            split_program=program, remap_program=program, component_version_preserved=1,
                            same_verified_graph=1 if arm == 'compiled' else ''))
                        for shared in [0, 1]:
                            for method in ['split', 'remap']:
                                row, = [r for r in tagged['policy'] if r[1:5] == object_key
                                        and r[7:9] == [str(shared), method]]
                                wanted = -errno.EINVAL if version == 2 and (method == 'split' or not shared) else 0
                                assert list(map(int, row[5:7])) == [version, program]
                                assert list(map(int, row[9:])) == [wanted, 1]
                                checks.append(dict(**item, origin='new-after-rollback' if role else 'existing',
                                    shared=shared, method=method, result=wanted, passed=1,
                                    data_and_hole_passed=1 if method == 'remap' else ''))
                    assert all(records.index(r) < records.index(update)
                               for r in tagged['policy'] if r[1:4] == key)
        outcome, = [r for r in totals if r['arm'] == arm]
        outcome.update(refused_constructors=int(outcome['refused_constructors'])+8,
            real_split_requests=int(outcome['real_split_requests'])+32,
            remap_requests=int(outcome['remap_requests'])+32,
            remap_successes=int(outcome['remap_successes'])+24,
            remap_refusals=int(outcome['remap_refusals'])+8,
            refused_component_updates=8, post_rollback_files=8, rollback_temporary_ranges=64)
        outcomes.append(dict(arm=arm, refused_updates=8, flag_values=2,
            retained_versions=2, existing_object_observations=8, new_file_observations=8,
            split_requests=32, split_successes=16, split_refusals=16,
            remap_requests=32, remap_successes=24, remap_refusals=8,
            selector_or_flag_errors=0, descriptor_leaks=0, method_errors=0))
    for name, data in [('rollback-updates', updates), ('rollback-objects', objects),
                       ('rollback-checks', checks), ('rollback-outcomes', outcomes),
                       ('factory-outcomes', totals)]:
        save(args.out, name, data)
    assert all(p.stat().st_size <= 1000000 for p in args.out.glob('*.csv'))


if __name__ == '__main__':
    main()
