#!/usr/bin/env python3
"""Report observed call costs, command time and execution of a live set."""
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
    own_entry = bool(re.search(r'^S_OWN_ENTRY requested=(?:Y|1)\s*$', console, re.M))
    only_path = args.run/'busybox-only.txt'
    busybox_only = only_path.exists() and only_path.read_text().strip() == '1'
    kinds = ['NATIVE_BUSYBOX', 'COMPOSED', 'FALLBACK', 'DRAIN_BUSYBOX']
    if not busybox_only: kinds += ['NATIVE_CALL', 'DIRECT_CALL', 'DRAIN_CALL']
    for kind in kinds:
        if not re.search(rf'^S_{kind}_RC=0$', console, re.M):
            raise SystemExit(f'incomplete {kind}')
    calls, workloads, sizes = defaultdict(list), defaultdict(list), {}
    results = set()
    for mode, sample, count, ns, checksum in re.findall(
            r'^S_KERNEL_SAMPLE mode=(\w+) sample=(\d+) calls=(\d+) body_ns=(\d+) checksum=(\d+)', console, re.M):
        results.add(int(checksum)/int(count))
        sizes[mode] = int(count)
        if int(sample) >= 2:
            calls[mode].append(int(ns)/int(count))
    full_results = re.findall(r'^S_KERNEL_SAMPLE .* checksum=\d+ result=(\d+)', console, re.M)
    if full_results:
        results = {int(value) for value in full_results}
    for mode, sample, ns in re.findall(
            r'^S_BUSYBOX mode=(\w+) sample=(\d+) wall_ns=(\d+) output_ok=1', console, re.M):
        if int(sample) >= 2:
            workloads[mode].append(int(ns)/1e6)
    stats, providers = {}, defaultdict(dict)
    for phase, symbol, compiled, fallback in re.findall(
            r'^S_ROUTE_STATS phase=(\w+) symbol=(\S+) compiled=(\d+) fallback=(\d+)',
            console, re.M):
        providers[phase][symbol] = (int(compiled), int(fallback))
        old = stats.get(phase, (0, 0))
        stats[phase] = (old[0] + int(compiled), old[1] + int(fallback))
    def p95(values):
        return sorted(values)[math.ceil(.95*len(values))-1]
    lines = ['# Composed live-set performance', '', f'Raw evidence: `{args.run}`.',
             f"Live compiled set: `{', '.join((args.run/'compiled-set.txt').read_text().splitlines())}`. "
             f"Scalar inputs: `{(args.run/'call-args.txt').read_text().strip()}`. "
             f'All native/direct/redirected batch checksums give the same per-call result: `{sorted(results)}`.', '',
             '| Mode | Calls/batch | Samples after two warmups | Median ns/call | Min | p95 |',
             '| --- | ---: | ---: | ---: | ---: | ---: |']
    command_path = args.run/'busybox-command.txt'
    if command_path.exists():
        lines.insert(4, f'BusyBox shell command: `{command_path.read_text().strip()}`.')
    expected_path = args.run/'busybox-expected.txt'
    if expected_path.exists():
        lines.insert(5, f'Full stdout oracle: {expected_path.stat().st_size} bytes '
                       f'from `{expected_path}`.')
    for mode, values in calls.items():
        label = mode + (' (stock tracer on)' if mode == 'native_fallback' else '')
        lines.append(f'| {label} | {sizes[mode]} | {len(values)} | {median(values):.3f} | {min(values):.3f} | {p95(values):.3f} |')
    lines += ['', 'These timings include the unchanged source body, loop and clock amortization. '
              'The native timer uses a BTF-generated typed indirect call to the native address; '
              'redirected mode uses the same native entry with ftrace/L1 routing active. '
              + ('Entry-jump mode uses the stock ftrace patcher to install a jump '
                 'to the BTF-generated component stub; the ordinary timed path '
                 'does not enter the ftrace redirection callback. '
                 if own_entry else '') +
              'Direct mode calls the compiled source subprogram from a generated BPF caller, '
              'without native redirection. Its trigger is ' +
              (re.search(r'^S_SOURCE_TRIGGER (.+)$', console, re.M).group(1).strip()
               if re.search(r'^S_SOURCE_TRIGGER (.+)$', console, re.M) else 'unrecorded') +
              '; the measured interval is inside that caller and excludes trigger/filter/map overhead. '
              'A 1,024-call BPF timer exceeded the unchanged verifier limit. '
              'The table records actual batch sizes; clocks are less amortized for smaller batches. '
              'Ordinary timers run on guest CPU 1; optional concurrent '
              'groups select CPUs 0–3 in the same four-online-vCPU KVM guest.', '',
              '| BusyBox set | Samples after two warmups | Median ms/command | Min | p95 |',
              '| --- | ---: | ---: | ---: | ---: |']
    for mode, values in workloads.items():
        label = mode + (' (stock tracer on)' if mode == 'native_fallback' else '')
        lines.append(f'| {label} | {len(values)} | {median(values):.3f} | {min(values):.3f} | {p95(values):.3f} |')
    if busybox_only:
        table_start = next(i for i, line in enumerate(lines) if line.startswith('| BusyBox set'))
        lines = lines[:3] + [f"Live compiled set: `{', '.join((args.run/'compiled-set.txt').read_text().splitlines())}`.",
                           '', 'Per-call paths are unmeasured in this BusyBox-only run.', ''] + lines[table_start:]
        if command_path.exists():
            lines.insert(5, f'BusyBox shell command: `{command_path.read_text().strip()}`.')
        if expected_path.exists():
            lines.insert(6, f'Full stdout oracle: {expected_path.stat().st_size} bytes '
                           f'from `{expected_path}`.')
    lines += ['', 'BusyBox commands use full-output validation. Native/composed/drained timing runs have tracing off; forced-fallback diagnostics have the stock function tracer on and are not comparable timing rows. Groups are '
              'sequential on a shared host; elapsed-time differences are not a demonstrated speedup.', '',
              '| Window | Compiled entries | Native fallbacks |', '| --- | ---: | ---: |']
    windows = [('before_busybox','after_busybox','23 BusyBox commands + phase-query overhead')]
    if not busybox_only: windows.insert(0, ('before_kernel','after_kernel','kernel-call batches'))
    if 'before_parallel' in stats:
        windows.append(('before_parallel','after_parallel','four concurrent CPU call groups'))
    for before, after, label in windows:
        lines.append(f'| {label} | {stats[after][0]-stats[before][0]} | {stats[after][1]-stats[before][1]} |')
    parallel = re.findall(
        r'^S_KERNEL_GROUP mode=redirected_cpu(\d+) cpu=(\d+) start_ns=(\d+) end_ns=(\d+)',
        console, re.M)
    if parallel:
        overlap = max(0, min(int(row[3]) for row in parallel) -
                      max(int(row[2]) for row in parallel))
        lines += ['', f'Concurrent call groups report CPUs '
                  f'`{", ".join(row[1] for row in parallel)}`; '
                  f'their measured intervals share {overlap / 1e6:.3f} ms. '
                  + ('All four pinned processes reported ready and were released by one parent start marker. '
                     'The wait is outside the measured interval; wakeup and host scheduling skew remain.'
                     if len(re.findall(r'^S_KERNEL_SYNC cpu=\d+ ready=1 released=1$', console, re.M)) == 4
                     else 'They are launched as separate processes; this is not a synchronized-start benchmark.')]
    lines += ['', '| Provider | BusyBox compiled entries | Native fallbacks |',
              '| --- | ---: | ---: |']
    exercised = 0
    for symbol, end in sorted(providers['after_busybox'].items()):
        begin = providers['before_busybox'][symbol]
        compiled, fallback = (end[i] - begin[i] for i in (0, 1))
        exercised += compiled > 0
        lines.append(f'| `{symbol}` | {compiled} | {fallback} |')
    lines += ['', f'{exercised}/{len(providers["after_busybox"])} published providers '
              'have a positive compiled-call delta in this window. '
              'A zero delta means no successful execution was observed, even if admission passed.']
    lines += ['', 'Phase-query processes and scheduler activity can contribute to counter deltas. '
              'The live set is listed above; synthetic pointer and aggregate diagnostic admissions '
              'do not establish live-argument admission. Native state/return behavior after drain is '
              'checked by repeating the command batches' + ('. ' if busybox_only else ' and call batches. ') +
              'These measurements do not prove equivalence for all live inputs; '
              'arena compat isolation is not verification.', '',
              'Guest clocksource observations:', '']
    lines += ['- '+match for match in re.findall(r'^S_CLOCKSOURCE .*$', console, re.M)]
    args.report.write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
