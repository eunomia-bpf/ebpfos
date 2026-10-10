#!/usr/bin/env python3
"""Compare retained call/command samples from completed composed KVM runs."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
from statistics import median


def samples(run):
    console = (run / 'console.log').read_text()
    values = defaultdict(list)
    for mode, sample, count, ns in re.findall(
            r'^S_KERNEL_SAMPLE mode=(\w+) sample=(\d+) calls=(\d+) body_ns=(\d+)',
            console, re.M):
        if int(sample) >= 2:
            values['parallel' if mode.startswith('redirected_cpu') else mode].append(
                int(ns) / int(count))
    for mode, sample, ns in re.findall(
            r'^S_BUSYBOX mode=(\w+) sample=(\d+) wall_ns=(\d+) output_ok=1',
            console, re.M):
        if int(sample) >= 2:
            values['busybox_' + mode].append(int(ns) / 1e6)
    clocks = set(re.findall(r'^S_CLOCKSOURCE phase=\w+ source=(\S+)', console, re.M))
    return values, clocks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, nargs='+', required=True)
    parser.add_argument('--candidate', type=Path, nargs='+', required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    groups = {'baseline': args.baseline, 'candidate': args.candidate}
    pooled = {name: defaultdict(list) for name in groups}
    clocks = set()
    synchronized = []
    lines = ['# Composed route comparison', '',
             '| Run | Native ns/call | Redirected ns/call | Linked ns/call | Concurrent pooled ns/call | BusyBox composed ms |',
             '| --- | ---: | ---: | ---: | ---: | ---: |']
    columns = ['native_kernel', 'redirected', 'source_direct', 'parallel', 'busybox_composed']
    reference = args.baseline[0]
    for group, runs in groups.items():
        for run in runs:
            # These prevent the observed clock/configured-workload comparison mistakes.
            for filename in ('compiled-set.txt', 'call-args.txt', 'busybox-command.txt'):
                if (run / filename).read_bytes() != (reference / filename).read_bytes():
                    raise SystemExit(f'{run}: different {filename}')
            values, sources = samples(run)
            clocks.update(sources)
            console = (run / 'console.log').read_text()
            synchronized.append(len(re.findall(
                r'^S_KERNEL_SYNC cpu=\d+ ready=1 released=1$', console, re.M)) == 4)
            lines.append('| `' + str(run) + '` | ' + ' | '.join(
                f'{median(values[key]):.3f}' if values[key] else 'unmeasured'
                for key in columns) + ' |')
            for key, rows in values.items():
                pooled[group][key].extend(rows)
    if len(clocks) != 1:
        raise SystemExit(f'different observed clocks: {clocks}')
    lines += ['', f'Observed guest clocksource: `{next(iter(clocks))}`.', '',
              '| Pooled retained samples | Baseline median | Candidate median | Change |',
              '| --- | ---: | ---: | ---: |']
    for key in columns:
        before, after = (pooled[group][key] for group in groups)
        if not before or not after:
            continue
        a, b = median(before), median(after)
        lines.append(f'| {key} ({len(before)}/{len(after)} samples) | {a:.3f} | {b:.3f} | {(b/a-1)*100:+.1f}% |')
    lines += ['', 'Units are ns/call, except BusyBox ms/command. Each run drops two warmups. '
              + ('Concurrent CPU groups wait for all four ready processes before a parent release; '
                 'wakeup skew and changing overlap remain in their retained batches. '
                 if all(synchronized) else
                 'Concurrent CPU groups start independently; pooled medians describe their retained batches. ') +
              'Clock/loop amortization and shared-host scheduling remain in the samples. '
              'Repeated sequential guests do not establish a causal BusyBox speedup. '
              'Admission, full return/output checks and fallback/drain evidence are in each run and its perf.md.', '']
    args.report.write_text('\n'.join(lines))


if __name__ == '__main__':
    main()
