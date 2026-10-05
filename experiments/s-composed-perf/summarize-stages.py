#!/usr/bin/env python3
"""Report median ordered-TSC intervals without hiding probe perturbation."""
import argparse
import re
import statistics
from pathlib import Path

LABELS = [
    'native call / entry-slot jump / stub prologue',
    'stub argument frame / route prologue',
    'route gate acquisition',
    'result scope / token / frame staging',
    'IRQ dispatch prologue / epoch lease acquisition',
    'provider validation',
    'stock BPF entry / binding invocation acquisition',
    'compiled root body including result kfunc',
    'stock BPF exit / binding invocation release / metadata',
    'epoch lease release',
    'scope restoration / result commit / route gate release',
    'route return to stub',
    'stub return to native caller',
]
GROUPS = {
    'call and jump': [0],
    'route gate and epoch lease': [2, 4, 9],
    'argument frame and staging': [1, 3],
    'program entry': [5, 6],
    'compiled body and result kfunc': [7],
    'return including invocation and route-gate release': [8, 10, 11, 12],
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('console', type=Path)
    args = ap.parse_args()
    rows, overhead = [], []
    for match in re.finditer(r'S_STAGES mode=\S+ sample=(\d+) calls=(\d+) tsc_khz=(\d+) stamp_cycles=(\d+) deltas=([\d,]+)', args.console.read_text()):
        sample, calls, khz, stamp = map(int, match.groups()[:4])
        if sample < 2:
            continue
        scale = 1e6 / khz / calls
        values = [int(x) * scale for x in match[5].split(',')]
        if len(values) != len(LABELS):
            raise ValueError('incomplete stage row')
        rows.append(values)
        overhead.append(stamp * scale)
    if not rows:
        raise ValueError('no complete stage samples')
    calibration = statistics.median(overhead)
    print(f'Adjacent probe-call ordered-TSC calibration: {calibration:.3f} ns; {len(rows)} samples.')
    print('Intervals are instrumented observations; corrected values subtract one adjacent probe-call calibration per interval.')
    print('Probes serialize execution and alter code layout; corrected values are estimates, not additive uninstrumented costs.')
    print('| Interval | Raw ns | Corrected estimate ns |')
    print('| --- | ---: | ---: |')
    for i, label in enumerate(LABELS):
        raw = statistics.median(row[i] for row in rows)
        print(f'| {label} | {raw:.3f} | {raw-calibration:.3f} |')
    print('\n| Group | Raw ns | Corrected estimate ns |')
    print('| --- | ---: | ---: |')
    for label, indices in GROUPS.items():
        raw = statistics.median(sum(row[i] for i in indices) for row in rows)
        print(f'| {label} | {raw:.3f} | {raw-len(indices)*calibration:.3f} |')
    print('Pointer argument accessors and native writeback staging: zero on this scalar target.')


if __name__ == '__main__':
    main()
