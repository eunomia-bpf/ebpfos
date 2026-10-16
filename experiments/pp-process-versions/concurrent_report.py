#!/usr/bin/env python3
"""Extract bounded shared-mm rebind concurrency checks and prior regressions."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys
from file_report import rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    subprocess.run([sys.executable, str(Path(__file__).with_name('rebind_report.py')),
                    '--run', str(a.run), '--out', str(a.out)], check=True)
    callers, updates, summaries = [], [], []
    for arm in ['native', 'compiled']:
        data = rows(a.run / arm, 'rebind.csv')
        selected = [r for r in data if r[0] == 'concurrent-caller']
        assert len(selected) == 4
        assert {(int(r[1]), int(r[2])) for r in selected} == {(g, t) for g in range(2) for t in range(2)}
        for r in selected:
            group, thread, deny, allow, stable, crossing, error = map(int, r[1:])
            assert error == 0 and deny >= 128 and allow >= 128 and stable >= 257
            assert deny + allow == stable + crossing
            callers.append(dict(arm=arm, group=group, thread=thread, deny_batches=deny, allow_batches=allow,
                                calls_per_batch=1024, completed_epoch_checks=stable,
                                update_crossing_batches=crossing, errors=error))
        for group, vmas in [(0, 36), (1, 34)]:
            r = next(r for r in data if r[:2] == ['concurrent-updates', str(group)])
            assert list(map(int, r[2:])) == [256, 256 * vmas, group, 0]
            assert sum(int(r[6]) for r in selected if int(r[1]) == group) > 0
            updates.append(dict(arm=arm, group=group, threads=2, updates=256,
                                changed_vma_bindings=256*vmas, final_version=group,
                                minimum_completed_epoch_checks=514, errors=0))
        current = [r for r in callers if r['arm'] == arm]
        summaries.append(dict(arm=arm, process_groups=2, caller_threads=4, updates=512,
                              changed_vma_bindings=17920,
                              measured_callback_invocations=1024*sum(r['deny_batches']+r['allow_batches'] for r in current),
                              completed_epoch_checks=sum(r['completed_epoch_checks'] for r in current),
                              update_crossing_batches=sum(r['update_crossing_batches'] for r in current), errors=0))
    for name, data in [('concurrent-callers', callers), ('concurrent-updates', updates),
                       ('concurrent-summary', summaries)]:
        with (a.out / (name + '.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
        assert (a.out / (name + '.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
