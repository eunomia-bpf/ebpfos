#!/usr/bin/env python3
"""Summarize guest timing samples; retain individual values in console.log."""
import argparse
from collections import defaultdict
import math
from pathlib import Path
import re
from statistics import median


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    console = (args.run/'console.log').read_text()
    if not re.search(r'^S_MEASURE_RC=0$', console, re.M):
        raise SystemExit('guest measurements did not complete successfully')
    calls, busybox = defaultdict(list), defaultdict(list)
    for mode, sample, count, elapsed in re.findall(
            r'^S_SAMPLE mode=(\w+) sample=(\d+) calls=(\d+) body_ns=(\d+)', console, re.M):
        if int(sample) >= 2:
            calls[mode].append(int(elapsed)/int(count))
    for mode, sample, elapsed in re.findall(
            r'^S_BUSYBOX mode=(\w+) sample=(\d+) wall_ns=(\d+) output_ok=1', console, re.M):
        if int(sample) >= 2:
            busybox[mode].append(int(elapsed)/1e6)
    def p95(values):
        return sorted(values)[math.ceil(.95*len(values))-1]
    lines = ['# KVM timing samples', '', f'Raw run: `{args.run}`. First two samples discarded as warmup.', '',
             '| BPF fixture mode | Samples | Median ns/iteration | Min | p95 |',
             '| --- | ---: | ---: | ---: | ---: |']
    for mode, values in calls.items():
        lines.append(f'| {mode} | {len(values)} | {median(values):.3f} | {min(values):.3f} | {p95(values):.3f} |')
    if 'compiled_direct' in calls and 'inline_control' in calls:
        delta = median(calls['compiled_direct']) - median(calls['inline_control'])
        lines += ['', f'Estimated added subprogram-call cost from the difference of group medians: **{delta:.3f} ns/iteration**. '
                  'Each iteration performs the scalar mix body; direct time includes that body and loop overhead. '
                  'Both modes read the kernel clock around 1,024 iterations, excluding userspace, '
                  'test-run dispatch and context-copy time. This is a synthetic compiled-call fixture, '
                  'not a kernel-function substitution. Unpaired sample groups and shared-host scheduling '
                  'limit the precision of the difference.']
    lines += ['', '| BusyBox mode | Samples | Median ms/command | Min | p95 |',
              '| --- | ---: | ---: | ---: | ---: |']
    for mode, values in busybox.items():
        lines.append(f'| {mode} | {len(values)} | {median(values):.3f} | {min(values):.3f} | {p95(values):.3f} |')
    lines += ['', 'BusyBox elapsed time uses guest CLOCK_MONOTONIC immediately before fork through waitpid. '
              'It includes process setup, exec, pipes and shell exit; temporary-output file setup and '
              'byte-for-byte result validation occur outside the timed window. Every command must '
              'return zero and produce `EBPFOS\\nhello from the initramfs\\n`. Function tracing is off '
              'during timing and captured in a later, separate window. Native-kernel-call cost, '
              'redirected-call cost and composed BusyBox time remain unmeasured in this run.']
    args.report.write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
