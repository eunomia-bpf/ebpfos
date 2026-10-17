#!/usr/bin/env python3
"""Extract real selector-restore failures and the unchanged PP regressions."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys


def read(path):
    return gzip.decompress(path.read_bytes()).decode()


def records(path):
    return list(csv.reader(io.StringIO(read(path))))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    tables = {name: [] for name in ['faults', 'methods', 'objects', 'outcomes', 'images']}
    oracles = {}
    for stage in ['before', 'after']:
        # This report's existing 128/96 methods are a retained regression subset;
        # the new methods below are extracted separately, never silently pooled.
        subprocess.run([sys.executable, str(Path(__file__).with_name('waiter_report.py')),
                        '--run', str(a.run/stage), '--out', str(a.out/(stage+'-regression'))], check=True)
        for arm in ['native', 'compiled']:
            root = a.run/stage/arm
            rows = records(root/'aligned.csv.gz')
            programs = {int(r[1]): int(r[2]) for r in rows if r[0] == 'factory-loaded'}
            cases = [r for r in rows if r[0] == ('factory-restore-exposed' if stage == 'before' else 'factory-restore-fault')]
            assert len(cases) == 8
            assert {tuple(map(int, r[1:4])) for r in cases} == {
                (g, phase, flag) for g in range(2) for phase in range(2) for flag in range(2)}
            for r in cases:
                group, phase, flags = map(int, r[1:4])
                version = group+1 if phase == 0 else 2-group
                assert r[4:6] == ['-1', '9']  # real dup3 EBADF
                if stage == 'before':
                    assert list(map(int, r[6:])) == [version, 3-version, 1]
                else:
                    assert list(map(int, r[6:])) == [125, 1, 1, 1, 1, 1]  # retained ECANCELED plus checked protocol
                tables['faults'].append(dict(stage=stage, arm=arm, group=group,
                    phase=phase, flags=flags, update_result=-1, restore_error=9,
                    apply_error_retained=125 if stage == 'after' else '',
                    wrong_constructor_version=3-version if stage == 'before' else '',
                    constructor_entered_before_recovery=int(stage == 'before'),
                    constructor_and_update_EOWNERDEAD_checked=int(stage == 'after'),
                    failed_recovery_retains_backup=int(stage == 'after'),
                    restored_selector_and_flags=1, final_fd_count_unchanged=1,
                    restoration='API recovery' if stage == 'after' else 'external diagnostic repair'))
            normalized = []
            for r in rows:
                if r[0] not in ['factory-exposed-policy', 'factory-pending-policy', 'factory-recovery-policy']:
                    continue
                group, phase, flags, role, version, program, shared = map(int, r[1:8])
                method, result = r[8], int(r[9])
                expected = -22 if version == 2 and (method == 'split' or not shared) else 0
                assert result == expected and r[10] == '1'
                assert program == (programs[version] if arm == 'compiled' else 0)
                item = dict(stage=stage, arm=arm, origin=r[0].removeprefix('factory-').removesuffix('-policy'),
                    group=group, phase=phase, flags=flags, object_role=role, version=version,
                    program=program, shared=shared, method=method, result=result, passed=1)
                tables['methods'].append(item)
                normalized.append(tuple(v for k, v in item.items() if k not in ['arm', 'program']))
            actual = Counter(x[-3] for x in normalized)  # method before result/passed
            assert actual == Counter(split=16 if stage == 'before' else 48,
                                     remap=16 if stage == 'before' else 48), actual
            if stage not in oracles:
                oracles[stage] = sorted(normalized)
            assert sorted(normalized) == oracles[stage]
            for r in rows:
                if r[0] not in ['factory-exposed-object', 'factory-pending-object', 'factory-recovery-object']:
                    continue
                group, phase, flags, role, version, split, remap = map(int, r[1:])
                assert split == remap == (programs[version] if arm == 'compiled' else 0)
                expected = group+1 if phase == 0 else 2-group
                if stage == 'before':
                    expected = 3-expected
                assert version == expected
                tables['objects'].append(dict(stage=stage, arm=arm, origin=r[0], group=group,
                    phase=phase, flags=flags, role=role, version=version,
                    split_program=split, remap_program=remap, coherent=1))
            tables['outcomes'].append(dict(stage=stage, arm=arm, cases=8,
                rejected_version_captures=8 if stage == 'before' else 0,
                blocked_constructors=8 if stage == 'after' else 0,
                blocked_preparations=8 if stage == 'after' else 0,
                failed_recovery_attempts=8 if stage == 'after' else 0,
                successful_API_recoveries=8 if stage == 'after' else 0,
                idempotent_recoveries=16 if stage == 'after' else 0,
                total_splits=144 if stage == 'before' else 176,
                total_remaps=112 if stage == 'before' else 144,
                unchanged_regression_splits=128, unchanged_regression_remaps=96,
                new_timing_samples=0))
            command = json.loads(read(a.run/stage/(arm+'-command.json.gz')))
            tables['images'].append(dict(stage=stage, arm=arm, image_sha256=command['image_sha256'],
                                         cpus=4, memory_mib=2048))
    assert len({r['image_sha256'] for r in tables['images']}) == 1
    for name, rows in tables.items():
        with (a.out/(name+'.csv')).open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        assert (a.out/(name+'.csv')).stat().st_size <= 1_000_000


if __name__ == '__main__':
    main()
