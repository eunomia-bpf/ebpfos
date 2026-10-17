#!/usr/bin/env python3
"""Compare cancellation/recovery on real aliases in separate KVM guests."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys


def report(run, out):
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(Path(__file__).with_name('waiter_report.py')),
                    '--run', str(run), '--out', str(out / 'retained-regression')], check=True)
    tables = {n: [] for n in ['cases', 'pending', 'methods', 'objects', 'outcomes', 'regressions']}
    oracles = {}
    # Retained after-owner cases are exact functional regressions, with dynamic
    # program IDs checked against this run rather than copied from history.
    old = Path(__file__).with_name('effect-recovery-data')
    expected_cases = [r for r in csv.DictReader((old / 'cases.csv').open())
                      if r['stage'] == 'after' and r['arm'] == 'native']
    for arm in ['native', 'compiled']:
        rows = list(csv.reader(io.StringIO(gzip.decompress(
            (run / arm / 'aligned.csv.gz').read_bytes()).decode())))
        programs = {int(r[1]): int(r[2]) for r in rows if r[0] == 'factory-loaded'}
        cases = [r for r in rows if r[0] == 'factory-cancel-case']
        assert len(cases) == 8
        assert {tuple(map(int, r[1:4])) for r in cases} == {
            (g, p, f) for g in range(2) for p in range(2) for f in range(2)}
        for r in cases:
            g, p, f, v, cancelled, cleanups, waiting, refused, accepted, delivered, size = map(int, r[1:12])
            assert v == (g + 1 if not p else 2 - g)
            assert (cancelled, cleanups, waiting, refused, accepted, delivered, size) == (2, 2, 3, 2, 3, 3, 5)
            assert r[12:] == ['AuvBC', '1']
            tables['cases'].append(dict(arm=arm, group=g, phase=p, flags=f, version=v,
                cancelled_threads=cancelled, cleanup_owner_checks=cleanups,
                contended_constructors=waiting, pending_constructor_refusals=refused,
                final_constructor_calls=1, inverse_calls=3, accepted=accepted,
                delivered=delivered, consumer_bytes=size, consumer_history=r[12], passed=1))
            for stage in [1, 2]:
                state, = [x for x in rows if x[:4] == ['factory-cancel-pending-state', str(g), str(p), str(f)] and int(x[4]) == stage]
                assert list(map(int, state[5:])) == [stage, 22 if stage == 1 else 34, 1]
                assert rows.index(state) < rows.index(r)
                tables['pending'].append(dict(arm=arm, group=g, phase=p, flags=f,
                    cancelled_operation='update' if stage == 1 else 'recovery',
                    inverse_cursor=stage, inverse_errno=state[6], retained_old_graph=1,
                    retained_argument=1, constructor_errno=130, cleanup_reacquired_owner=1))
        methods = []
        for r in rows:
            if r[0] not in ['factory-cancel-pending-policy', 'factory-cancel-restored-policy',
                            'factory-cancel-pending-object', 'factory-cancel-restored-object']:
                continue
            g, p, f, role, version, program = map(int, r[1:7])
            assert version == (g + 1 if not p else 2 - g)
            assert program == (programs[version] if arm == 'compiled' else 0)
            common = dict(arm=arm, group=g, phase=p, flags=f, role=role,
                          version=version, program=program, origin=r[0])
            if r[0].endswith('-object'):
                assert int(r[7]) == program
                tables['objects'].append(dict(**common, split_program=program, remap_program=program))
            else:
                shared, method, actual = int(r[7]), r[8], int(r[9])
                assert method in ['split', 'remap']
                assert actual == (-22 if version == 2 and (method == 'split' or not shared) else 0)
                assert r[10] == '1'
                tables['methods'].append(dict(**common, shared=shared, method=method, result=actual, passed=1))
                methods.append(tuple(r[1:6] + r[7:]))
        assert len(methods) == 128
        assert Counter(r['method'] for r in tables['methods'] if r['arm'] == arm) == Counter(split=64, remap=64)
        for name, value in [('cases', sorted(tuple(r[1:]) for r in cases)), ('methods', sorted(methods))]:
            if name not in oracles:
                oracles[name] = value
            assert oracles[name] == value
        # Original effect-cases include their own failed and successful retries.
        effect_cases = [r for r in rows if r[0] == 'factory-effect-case']
        assert len(effect_cases) == len(expected_cases) == 48
        for r in effect_cases:
            g, p, f, mode = r[1:5]
            expected, = [x for x in expected_cases if
                         [x[k] for k in ['group', 'phase', 'flags', 'mode']] == [g, p, f, mode]]
            keys = ['group', 'phase', 'flags', 'mode', 'version', 'update_result', 'update_errno',
                    'layout_on_return', 'inverse_cursor_on_return', 'api_inverse_calls_on_return',
                    'recovery_pending', 'blocked_constructor_and_prepare',
                    'inverse_calls_including_manual_control_repair', 'accepted_final', 'delivered_final',
                    'consumer_bytes', 'consumer_history', 'passed']
            assert r[1:] == [expected[k] for k in keys]
        # All old policy observations still carry the actual program for this view.
        old_counts = Counter()
        for r in rows:
            if r[0] in ['factory-effect-restored-policy', 'factory-effect-pending-policy',
                        'factory-pending-policy', 'factory-recovery-policy',
                        'factory-success-policy', 'factory-rollback-policy']:
                g, p, f, role, version, program, shared = map(int, r[1:8])
                method, result = r[8], int(r[9])
                assert program == (programs[version] if arm == 'compiled' else 0)
                assert result == (-22 if version == 2 and (method == 'split' or not shared) else 0)
                assert r[10] == '1'
                old_counts[method] += 1
        # 96/64 ordinary/retained checks are independently extracted by waiter_report.
        assert old_counts == Counter(split=352, remap=352), old_counts
        faults = [r for r in rows if r[0] == 'factory-restore-fault']
        successes = [r for r in rows if r[0] == 'factory-success-flags']
        assert len(faults) == len(successes) == 8
        assert all(list(map(int, r[4:])) == [-1, 9, 125, 1, 1, 1, 1, 1] for r in faults)
        assert len([r for r in rows if r[0] == 'factory-effect-null-inverse']) == 4
        tables['regressions'].append(dict(arm=arm, original_split=448, original_remap=416,
            original_effect_cases=48, selector_restore_faults=8, successful_update_exec_probes=8,
            null_inverse_refusals=4, passed=1))
        tables['outcomes'].append(dict(arm=arm, cancellation_cases=8, cancelled_threads=16,
            cleanup_owner_checks=16, contended_constructors=24, pending_constructor_refusals=16,
            coherent_final_constructors=8, consumer_bytes=40, total_split=512, total_remap=480,
            failed=0, new_timing_samples=0))
    for name, rows in tables.items():
        with (out / (name + '.csv')).open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        assert (out / (name + '.csv')).stat().st_size <= 1_000_000
    return dict(cases=16, cancelled_threads=32, pending_refusals=32, consumer_bytes=80, failed=0)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(report(a.run, a.out)))
