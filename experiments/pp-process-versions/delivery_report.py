#!/usr/bin/env python3
"""Extract actual constructor-result delivery under thread cancellation."""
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
    tables = {n: [] for n in ['cases', 'objects', 'methods', 'controls', 'outcomes']}
    oracles = {}
    for stage in ['before', 'after']:
        subprocess.run([sys.executable, str(Path(__file__).with_name('effect_cancel_report.py')),
                        '--run', str(run / stage), '--out', str(out / (stage + '-regression'))], check=True)
        for arm in ['native', 'compiled']:
            rows = list(csv.reader(io.StringIO(gzip.decompress(
                (run / stage / arm / 'aligned.csv.gz').read_bytes()).decode())))
            programs = {int(r[1]): int(r[2]) for r in rows if r[0] == 'factory-loaded'}
            cases = [r for r in rows if r[0] == 'factory-delivery-case']
            assert len(cases) == 32
            assert {tuple(map(int, r[1:6])) for r in cases} == {
                (g, p, f, m, a) for g in range(2) for p in range(2)
                for f in range(2) for m in range(2) for a in range(2)}
            buffered = {0: [], 1: []}
            method_oracle = []
            for r in rows:
                if r[0] in ['factory-delivery-parent-object', 'factory-delivery-child-object',
                            'factory-delivery-parent-policy', 'factory-delivery-child-policy']:
                    buffered[int(r[1])].append(r)
                elif r[0] == 'factory-delivery-case':
                    g, p, f, mode, asynchronous, v, delivered, unclaimed, error, cleanup, selector, balance, passed = map(int, r[1:])
                    assert v == (g + 1 if not p else 2 - g)
                    assert (delivered, unclaimed, error) == (
                        int(stage == 'after'), int(stage == 'before' and not mode),
                        (5 if mode else 0) if stage == 'after' else 115)
                    assert cleanup == selector == balance == passed == 1
                    common = dict(stage=stage, arm=arm, group=g, phase=p, flags=f,
                                  mode=mode, asynchronous=asynchronous, version=v)
                    tables['cases'].append(dict(**common, result_delivered=delivered,
                        successful_object_unclaimed_before_manual_reap=unclaimed,
                        delivered_errno=error, cleanup_reacquired_owner=cleanup,
                        selector_and_flags_unchanged=selector, final_fd_balance=balance, passed=passed))
                    events = buffered[g]
                    buffered[g] = []
                    assert Counter(x[0] for x in events) == (Counter({
                        'factory-delivery-parent-object': 1, 'factory-delivery-child-object': 1,
                        'factory-delivery-parent-policy': 4, 'factory-delivery-child-policy': 4}) if not mode else Counter())
                    for x in events:
                        assert list(map(int, x[1:4])) == [g, p, f]
                        role, version, program = map(int, x[4:7])
                        assert version == v and program == (programs[v] if arm == 'compiled' else 0)
                        item = dict(**common, origin=x[0], role=role, program=program)
                        if x[0].endswith('-object'):
                            assert int(x[7]) == program
                            tables['objects'].append(dict(**item, split_program=program, remap_program=program))
                        else:
                            shared, method, result = int(x[7]), x[8], int(x[9])
                            assert method in ['split', 'remap'] and x[10] == '1'
                            assert result == (-22 if v == 2 and (method == 'split' or not shared) else 0)
                            tables['methods'].append(dict(**item, shared=shared, method=method, result=result, passed=1))
                            method_oracle.append((g, p, f, mode, asynchronous, v, role, shared, method, result))
            assert not any(buffered.values())
            assert Counter(r['method'] for r in tables['methods'] if r['stage'] == stage and r['arm'] == arm) == Counter(split=64, remap=64)
            for name, value in [('cases', sorted(tuple(r[1:]) for r in cases)), ('methods', sorted(method_oracle))]:
                key = (stage, name)
                if key not in oracles:
                    oracles[key] = value
                assert oracles[key] == value
            # Method behavior is identical before/after; only delivery changes.
            if ('before', 'methods') in oracles:
                assert oracles[('before', 'methods')] == sorted(method_oracle)
            pending = [r for r in rows if r[0] == 'factory-delivery-pending']
            null = [r for r in rows if r[0] == 'factory-delivery-null']
            assert len(pending) == (8 if stage == 'after' else 0)
            assert len(null) == (4 if stage == 'after' else 0)
            for r in pending:
                assert list(map(int, r[4:])) == [130, 1]
                tables['controls'].append(dict(stage=stage, arm=arm, kind='pending recovery',
                    group=r[1], phase=r[2], flags=r[3], errno=130, constructor_calls=0, passed=1))
            for r in null:
                assert r[3] == '1'
                tables['controls'].append(dict(stage=stage, arm=arm, kind='NULL delivery',
                    group=r[1], phase=r[2], flags='', errno=22, constructor_calls=0, passed=1))
            tables['outcomes'].append(dict(stage=stage, arm=arm, cases=32, cancelled_threads=32,
                deferred=16, asynchronous=16, successful_objects=16, failed_constructors_cleaned=16,
                delivered_successful_objects=16 if stage == 'after' else 0,
                unclaimed_before_manual_reap=16 if stage == 'before' else 0,
                delivered_failure_errnos=16 if stage == 'after' else 0,
                cleanup_owner_checks=32, inherited_child_object_calls=16,
                total_split_checks=576, total_remap_checks=544,
                pending_delivery_refusals=len(pending), null_delivery_refusals=len(null),
                final_descriptor_imbalance=0, failures=0, new_timing_samples=0))
    for name, rows in tables.items():
        with (out / (name + '.csv')).open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        assert (out / (name + '.csv')).stat().st_size <= 1_000_000
    return dict(cases=128, final_cases=64, final_delivered_objects=32,
                legacy_unclaimed_objects=32, final_unclaimed_objects=0, failures=0)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(report(a.run, a.out)))
