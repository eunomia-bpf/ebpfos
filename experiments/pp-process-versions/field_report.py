#!/usr/bin/env python3
"""Extract real VMA-field decisions, data/COW checks and call-window costs."""
import argparse
import csv
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
from file_report import rows, read


def decision(version, shared, address):
    return -22 if version == 0 or (version == 2 and (not shared or address % 65536)) else 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    subprocess.run([sys.executable, str(Path(__file__).with_name('integrated_report.py')),
                    '--run', str(a.run), '--out', str(a.out), '--field-policy'], check=True)
    cases, costs, outcomes, registry = [], [], [], []
    for arm in ['native', 'compiled']:
        data = rows(a.run/arm, 'aligned.csv')
        count, registration, replacement = map(int, re.search(
            r'native kfunc set: count=(\d+) registration=(-?\d+) replacement=(-?\d+)',
            read(a.run/arm, 'kernel.log')).groups())
        assert count > 0 and registration == replacement == 0
        registry.append(dict(arm=arm, native_ids=count, registration=registration, replacement_registration=replacement))
        observed = [r for r in data if r[0] == 'field-case']
        samples = [r for r in data if r[0] == 'field-cost']
        assert len(observed) == 24 and len(samples) == 3072
        for group in range(2):
            for step in range(3):
                version = (group+step) % 3
                for shared in range(2):
                    for kind in range(2):
                        key = list(map(str, [group, step, version, shared, kind]))
                        r, = [r for r in observed if r[1:6] == key]
                        address = int(r[6])
                        assert address % 65536 == (0 if kind else 4096)
                        expected = decision(version, shared, address)
                        assert r[7:] == [str(expected), '1', '1']
                        chosen = [s for s in samples if s[1:6] == key]
                        assert len(chosen) == 128 and {int(s[6]) for s in chosen} == set(range(128))
                        assert all(int(s[7]) == address and int(s[8]) == 1024 and
                                   int(s[10]) == 1024*expected and int(s[11]) > 0 for s in chosen)
                        cases.append(dict(arm=arm, group=group, step=step, version=version,
                                          mapping='shared' if shared else 'private', argument='aligned' if kind else 'unaligned',
                                          address=address, result=expected, split_passed=1, alias_or_cow_passed=1))
        for version in range(3):
            for shared in range(2):
                for kind in range(2):
                    chosen = [s for s in samples if s[3:6] == list(map(str, [version, shared, kind]))]
                    assert len(chosen) == 256
                    ns = sorted(int(s[9])*1e6/int(s[8])/int(s[11]) for s in chosen)
                    costs.append(dict(arm=arm, version=version, mapping='shared' if shared else 'private',
                                      argument='aligned' if kind else 'unaligned', windows=256, calls_per_window=1024,
                                      median_ns_per_call=statistics.median(ns), p99_window_ns_per_call=ns[math.ceil(.99*len(ns))-1],
                                      max_window_ns_per_call=max(ns), extra_version_selection_instructions=0))
        outcomes.append(dict(arm=arm, process_groups=2, different_versions_per_step=1, steps=3, split_checks=24,
                             shared_alias_checks=12, private_cow_checks=12, measured_calls=3072*1024, errors=0))
    for name, records in [('field-cases', cases), ('field-costs', costs), ('field-outcomes', outcomes),
                           ('field-native-registry', registry)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
