#!/usr/bin/env python3
"""Check successful selector flags and real exec across separate KVM oracles."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys


def records(path):
    return list(csv.reader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    tables = {key: [] for key in ['updates', 'objects', 'methods', 'recovery', 'recovery-methods', 'outcomes', 'images']}
    for stage in ['before', 'after']:
        subprocess.run([sys.executable, str(Path(__file__).with_name('waiter_report.py')),
                        '--run', str(args.run/stage), '--out', str(args.out/(stage+'-regression'))], check=True)
        method_oracle = None
        for arm in ['native', 'compiled']:
            root = args.run/stage/arm
            rows = records(root/'aligned.csv.gz')
            programs = {int(row[1]): int(row[2]) for row in rows if row[0] == 'factory-loaded'}
            cases = [row for row in rows if row[0] == 'factory-success-flags']
            assert len(cases) == 8
            assert {tuple(map(int, row[1:4])) for row in cases} == {
                (g, phase, flag) for g in range(2) for phase in range(2) for flag in range(2)}
            for row in cases:
                group, phase, requested, original, installed, callback_flags, selected_flags, inherited, descriptors, restored = map(int, row[1:])
                assert original == (group+1 if phase == 0 else 2-group)
                assert installed == 3-original and descriptors == restored == 1
                assert callback_flags == selected_flags == (requested if stage == 'after' else 0)
                assert inherited == (1-requested if stage == 'after' else 1)
                tables['updates'].append(dict(stage=stage, arm=arm, group=group, phase=phase,
                    requested_flags=requested, old_version=original, installed_version=installed,
                    callback_flags=callback_flags, selected_flags=selected_flags,
                    selector_inherited_after_exec=inherited,
                    unwanted_inheritance=int(requested == 1 and inherited),
                    descriptor_count_unchanged=descriptors, original_version_restored=restored))
            for row in rows:
                if row[0] == 'factory-success-object':
                    group, phase, flags, role, version, split, remap = map(int, row[1:])
                    old = group+1 if phase == 0 else 2-group
                    assert version == (3-old if role else old)
                    assert split == remap == (programs[version] if arm == 'compiled' else 0)
                    tables['objects'].append(dict(stage=stage, arm=arm, group=group, phase=phase,
                        flags=flags, role='new' if role else 'existing', version=version,
                        split_program=split, remap_program=remap, coherent=1))
            methods = []
            for row in rows:
                if row[0] != 'factory-success-policy':
                    continue
                group, phase, flags, role, version, program, shared = map(int, row[1:8])
                method, result, passed = row[8], int(row[9]), int(row[10])
                old = group+1 if phase == 0 else 2-group
                assert version == (3-old if role else old)
                assert program == (programs[version] if arm == 'compiled' else 0)
                assert result == (-22 if version == 2 and (method == 'split' or not shared) else 0)
                assert passed == 1
                tables['methods'].append(dict(stage=stage, arm=arm, group=group, phase=phase,
                    flags=flags, role='new' if role else 'existing', version=version,
                    program=program, shared=shared, method=method, result=result, passed=passed))
                methods.append((group, phase, flags, role, version, shared, method, result, passed))
            assert Counter(row[-3] for row in methods) == Counter(split=32, remap=32)
            if method_oracle is None:
                method_oracle = sorted(methods)
            assert sorted(methods) == method_oracle
            faults = [row for row in rows if row[0] == 'factory-restore-fault']
            assert len(faults) == 8
            for row in faults:
                group, phase, flags, result, error, callback_error, *checks = map(int, row[1:])
                assert (result, error, callback_error) == (-1, 9, 125) and checks == [1]*5
                tables['recovery'].append(dict(stage=stage, arm=arm, group=group, phase=phase,
                    flags=flags, update_result=result, restore_error=error, callback_error=callback_error,
                    blocked_acquisition=1, failed_retry_retained_backup=1, recovered=1,
                    idempotent_checks=2, descriptors_and_flags_restored=1))
            # Keep all actual recovery method comparisons, in addition to the
            # waiter report's separate retained128/96 subset.
            recovery_methods = []
            for row in rows:
                if row[0] not in ['factory-pending-policy', 'factory-recovery-policy']:
                    continue
                group, phase, flags, role, version, program, shared = map(int, row[1:8])
                method, result, passed = row[8], int(row[9]), int(row[10])
                assert version == (group+1 if phase == 0 else 2-group)
                assert program == (programs[version] if arm == 'compiled' else 0)
                assert result == (-22 if version == 2 and (method == 'split' or not shared) else 0) and passed == 1
                tables['recovery-methods'].append(dict(stage=stage, arm=arm, origin=row[0],
                    group=group, phase=phase, flags=flags, role=role, version=version,
                    program=program, shared=shared, method=method, result=result, passed=passed))
                recovery_methods.append((group, phase, flags, role, version, shared, method, result, passed))
            assert Counter(row[-3] for row in recovery_methods) == Counter(split=48, remap=48)
            if arm == 'native':
                recovery_oracle = sorted(recovery_methods)
            assert sorted(recovery_methods) == recovery_oracle
            tables['outcomes'].append(dict(stage=stage, arm=arm, successful_candidate_updates=8,
                successful_restoring_updates=8, real_execs=8, unwanted_inheritances=4 if stage == 'before' else 0,
                correct_inheritable_execs=4, correct_close_on_execs=4 if stage == 'after' else 0,
                callback_flag_mismatches=4 if stage == 'before' else 0,
                contended_refusals=8, failed_selector_restorations=8, successful_recoveries=8,
                split_requests=208, remap_requests=176, new_timing_samples=0))
            command = json.loads(gzip.decompress((args.run/stage/(arm+'-command.json.gz')).read_bytes()))
            tables['images'].append(dict(stage=stage, arm=arm, image_sha256=command['image_sha256'],
                cpus=4, memory_mib=2048))
    assert len({row['image_sha256'] for row in tables['images']}) == 1
    for name, rows in tables.items():
        with (args.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        assert (args.out/(name+'.csv')).stat().st_size <= 1_000_000


if __name__ == '__main__':
    main()
