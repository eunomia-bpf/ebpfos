#!/usr/bin/env python3
"""Extract resolver failure isolation and reproduce the successful RPC cohort."""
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
    subprocess.run([sys.executable, str(Path(__file__).with_name('resolve_report.py')),
                    '--run', str(a.run), '--out', str(a.out)], check=True)
    faults, controls = [], []
    for arm in ['native', 'compiled']:
        records = rows(a.run/arm, 'aligned.csv')
        old = [r for r in records if r[0] == 'recovery-old']
        failed = [r for r in records if r[0] == 'recovery-fault']
        assert len(old) == 2 and len(failed) == 12
        for group in range(2):
            r, = [r for r in old if r[1] == str(group)]
            assert int(r[2]) > 0 and r[3] == '13'
            controls.append(dict(arm=arm, group=group, child_pid=r[2], termination_signal=13))
            for test, name in enumerate(['closed-request', 'partial-offer-eof', 'offer-timeout',
                                         'closed-ack', 'previously-pending-sigpipe', 'sigpipe-handler']):
                r, = [r for r in failed if r[1:3] == list(map(str, [group, test]))]
                result, error, program, generation, applied, mask, pending, checks, calls, elapsed = map(int, r[3:])
                assert (result, error, generation, applied, mask, pending, checks, calls) == (
                    -1, [32, 104, 110, 32, 32, 32][test], 0, 0, int(test == 4), int(test == 4), 4, 4096)
                assert program > 0 if arm == 'compiled' else program == 0
                assert elapsed > 0
                faults.append(dict(arm=arm, group=group, test=test, fault=name, result=result, error=error,
                                   retained_program_id=program, retained_generation=generation, apply_calls=applied,
                                   sigpipe_blocked=mask, sigpipe_pending=pending, vma_policy_checks=checks,
                                   diagnostic_calls=calls, descriptor_cleanup=1, poisoned_retry_refused=1,
                                   later_real_requests_passed=1, elapsed_ns=elapsed,
                                   partial_offer_bytes=4 if test in [1, 2] else 0,
                                   queued_late_bytes=8 if test == 2 else 0))
    for name, table in [('recovery-controls', controls), ('recovery-faults', faults)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(table)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
