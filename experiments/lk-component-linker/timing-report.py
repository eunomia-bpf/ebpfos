#!/usr/bin/env python3
"""Summarize existing-call timing estimates without hiding clock noise/outliers."""
import argparse
from collections import defaultdict
import csv
import importlib.util
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('lk_bundle_report', HERE / 'bundle-report.py')
bundle_report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundle_report)


def distribution(values):
    ordered = sorted(values)
    return {'samples': len(values), 'min': ordered[0], 'median': statistics.median(values),
            'mean': statistics.mean(values), 'p90': ordered[int((len(values) - 1) * .9)],
            'max': ordered[-1]}


def summarize(console):
    text = console.read_text()
    if 'LK_GUEST_RC=0' not in text:
        raise ValueError('timing guest did not finish successfully')
    samples, ranges, workloads, clocks = [], [], [], []
    for line in text.splitlines():
        if line.startswith('LK_TIME_SAMPLE '):
            row = bundle_report.fields(line)
            row['corrected_ns'] = row['elapsed_ns'] - row['control_ns']
            samples.append(row)
        elif line.startswith('LK_TIME_RANGE '):
            ranges.append(bundle_report.fields(line))
        elif line.startswith('LK_TIMED_WORKLOAD '):
            workloads.append(bundle_report.fields(line))
        elif line.startswith('LK_CLOCKSOURCE '):
            clocks.append(bundle_report.fields(line))
    if not workloads or not samples or any(w['tracing'] or w['observers'] or
                                           not w['output_equal'] or w['fallbacks'] for w in workloads):
        raise ValueError('timing needs untraced calls, equal output and zero fallbacks')
    expected = {(r['phase'], r['owner'], r['target'], r['cpu'], index)
                for r in ranges for index in range(r['begin'], min(r['end'], r['capacity']))}
    observed = {(r['phase'], r['owner'], r['target'], r['cpu'], r['index']) for r in samples}
    if expected != observed or len(samples) != len(observed):
        raise ValueError('missing or duplicate raw timing samples')
    clock_changes = []
    for workload in workloads:
        sources = [r['source'] for r in clocks if r['phase'] == workload['phase']]
        if len(sources) != 2 or len(set(sources)) != 1:
            clock_changes.append({'phase': workload['phase'], 'sources': sources})
    per_owner, per_phase = defaultdict(list), defaultdict(list)
    for row in samples:
        per_owner[(row['owner'], row['target'])].append(row)
        per_phase[(row['phase'], row['owner'], row['target'])].append(row)

    def stats(rows):
        return {key: distribution([r[key] for r in rows])
                for key in ('elapsed_ns', 'control_ns', 'corrected_ns')} | {
                    'negative_corrected_samples': sum(r['corrected_ns'] < 0 for r in rows)}

    return {'raw_console': str(console), 'workloads': workloads, 'clock_sources': clocks,
            'clock_changes_or_missing_records': clock_changes,
            'stable_clock_recorded': not clock_changes,
            'method': 'existing source call, paired ktime clock control; no call replay or synthetic pointer',
            'limit': 'instrumented single-call estimate includes body and argument/register setup; timer perturbation remains',
            'truncated_samples': sum(max(r['end'] - max(r['begin'], r['capacity']), 0) for r in ranges),
            'owners': [{'owner': owner, 'target': target, **stats(rows)}
                       for (owner, target), rows in sorted(per_owner.items())],
            'phases': [{'phase': phase, 'owner': owner, 'target': target, **stats(rows)}
                       for (phase, owner, target), rows in sorted(per_phase.items())]}, samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('console', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result, samples = summarize(args.console)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    with args.out.with_suffix('.tsv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(samples[0]), delimiter='\t')
        writer.writeheader(); writer.writerows(samples)
    print(json.dumps(result['owners']))


if __name__ == '__main__':
    main()
