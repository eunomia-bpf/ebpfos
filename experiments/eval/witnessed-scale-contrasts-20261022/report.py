#!/usr/bin/env python3
"""Separate measured batch controls from signed, inclusive call-count contrasts."""
import argparse
import csv
import gzip
import io
import json
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent


def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def table(path):
    with gzip.open(path, 'rt') as stream:
        return list(csv.DictReader(stream))


def stats(values):
    values = sorted(values)
    return dict(median=statistics.median(values), p05=values[math.ceil(.05 * len(values)) - 1],
                p95=values[math.ceil(.95 * len(values)) - 1], nonpositive=sum(x <= 0 for x in values))


def report(raw, destination):
    protocol = record(raw / 'plan.json.gz')
    source = raw / 'source'
    plan, state = record(source / 'plan.json.gz'), record(source / 'state.json.gz')
    if not state['complete'] or len(plan['functions']) != 27 or plan['workers'] != [1, 2, 4, 8, 16] or plan['clock'] != 'hpet':
        raise ValueError('requires completed 27-function HPET scale cohort')
    rows = [dict(kind='method', metric=k, value=v) for k, v in protocol.items()]
    for key, value in dict(clock='HPET batch brackets', guest_cpus=8, requests_per_caller=128,
                           contrasts='(1-0)/requests; (1024-0)/(1024*requests); (1024-1)/(1023*requests)',
                           pairing='Same copy/function/arm/workers/block; distinct sequential windows, not simultaneous.',
                           interpretation='One caller: inclusive time per extra loop call. Multiple callers: makespan per aggregate extra call, not latency or CPU time.',
                           inclusions='Input preparation, loop/readback, API and coordination variance; subtraction assumes no cost decomposition.',
                           ratios='Only if all 48 native 1024-minus-1 differences are positive; no windows dropped or negatives clipped.',
                           threshold='All six loaded instances need positive native and compiled contrasts in every block. Unstable functions remain in denominator.').items():
        rows.append(dict(kind='method', metric=key, value=value))
    measurements = []
    source_summary = table(source / 'report.csv.gz')
    source_counts = {r['metric']: int(r['value']) for r in source_summary if r['kind'] == 'count'}
    for metric in ['KVM_boots', 'admitted_loads', 'timed_requests', 'output_checks', 'source_call_sites']:
        rows.append(dict(kind='source_count', metric=metric, value=source_counts[metric]))
    baseline = {(r['function'], r['copy'], r['arm'], r['workers']): r for r in source_summary if r['kind'] == 'batch_quantile'}
    for copy in [1, 2]:
        for fixture, function in plan['functions'].items():
            cases = table(source / f'copy-{copy}' / (fixture + '-cases.csv.gz'))
            indexed = {(r['arm'], int(r['block']), int(r['count']), int(r['workers'])): r for r in cases}
            if len(indexed) != 2880 or len(cases) != 2880:
                raise ValueError('incomplete or duplicated timing population')
            for workers in plan['workers']:
                requests = workers * 128
                def elapsed(arm, count):
                    group = [indexed[arm, b, count, workers] for b in range(48)]
                    if any(int(r['requests']) != requests for r in group):
                        raise ValueError('changed request population')
                    return [int(r['batch_ns']) for r in group]
                native = {c: elapsed('native', c) for c in [0, 1, 1024]}
                for arm in plan['arms'][1:]:
                    compiled = {c: elapsed(arm, c) for c in [0, 1, 1024]}
                    row = dict(kind='contrast', function=function, copy=copy, arm=arm, workers=workers,
                               oversubscribed=workers > 8, blocks=48, requests=requests)
                    differences = {}
                    for label, arrays in [('native', native), ('compiled', compiled)]:
                        for count in [0, 1, 1024]:
                            for statistic, value in stats(arrays[count]).items():
                                if statistic != 'nonpositive':
                                    row[f'{label}_{count}_batch_{statistic}_ns'] = value
                        for high, low in [(1, 0), (1024, 0), (1024, 1)]:
                            values = [(h - l) / (requests * (high - low)) for h, l in zip(arrays[high], arrays[low])]
                            differences[label, high, low] = values
                            for statistic, value in stats(values).items():
                                row[f'{label}_{high}_minus_{low}_{statistic}' + ('' if statistic == 'nonpositive' else '_ns_per_call')] = value
                    nd, cd = differences['native', 1024, 1], differences['compiled', 1024, 1]
                    row['paired_ratio_available'] = all(x > 0 for x in nd)
                    row['all_positive_contrasts'] = all(x > 0 for x in nd + cd)
                    if row['paired_ratio_available']:
                        ratios = stats([c / n for c, n in zip(cd, nd)])
                        row.update(contrast_paired_ratio_median=ratios['median'], contrast_paired_ratio_p95=ratios['p95'])
                    old = baseline[function, str(copy), arm, str(workers)]
                    row.update(full_batch_paired_ratio_median=old['paired_batch_ratio_native'], full_batch_paired_ratio_p95=old['paired_batch_ratio_p95_native'])
                    rows.append(row)
                    measurements.append(row)
    for workers in plan['workers']:
        for key in ['paired_ratio_available', 'all_positive_contrasts']:
            complete = sum(all(r[key] for r in measurements if r['workers'] == workers and r['function'] == function) for function in plan['functions'].values())
            rows.append(dict(kind='eligibility_count', workers=workers, metric=key, value=complete, functions=27))
        for metric in ['contrast_paired_ratio_median', 'contrast_paired_ratio_p95', 'full_batch_paired_ratio_median', 'full_batch_paired_ratio_p95']:
            for percent in [10, 25, 50]:
                passed = 0
                for function in plan['functions'].values():
                    group = [r for r in measurements if r['function'] == function and r['workers'] == workers]
                    eligible = all(r['all_positive_contrasts'] for r in group) if metric.startswith('contrast_') else True
                    passed += eligible and all(float(r.get(metric, 'inf')) <= 1 + percent / 100 for r in group)
                rows.append(dict(kind='threshold_count', workers=workers, metric=metric, threshold_percent=percent, value=passed, functions=27))
    def thresholds(workers, metric):
        return '/'.join(str(next(r['value'] for r in rows if r['kind'] == 'threshold_count' and r['workers'] == workers and r['metric'] == metric and r['threshold_percent'] == p)) for p in [10, 25, 50])
    def eligible(workers):
        return next(r['value'] for r in rows if r['kind'] == 'eligibility_count' and r['workers'] == workers and r['metric'] == 'all_positive_contrasts')
    def span(key):
        group = [r[key] for r in measurements if r['workers'] == 1]
        return f'{min(group):.3f}–{max(group):.3f}'
    text = (f'Saved zero/one/1,024-call windows for 27 witnessed functions yield 810 signed-contrast cells across two KVM guests, three compiled instances per guest and 1/2/4/8/16 callers; no new guest execution or agent credit. At one caller, median (1,024−1)/1,023 costs span {span("compiled_1024_minus_1_median_ns_per_call")} ns per extra compiled loop call versus {span("native_1024_minus_1_median_ns_per_call")} ns native, including recipe/loop/readback work. At eight callers, {eligible(8)}/27 functions have positive native and compiled differences in every block of all six instances; eligible median-ratio threshold counts are {thresholds(8,"contrast_paired_ratio_median")} within 10%/25%/50% native, against {thresholds(8,"full_batch_paired_ratio_median")} for full batches. At 16 callers (eight CPUs, oversubscribed), {eligible(16)}/27 remain positive throughout. Parallel contrasts are makespan divided by aggregate extra calls, not per-call latency or CPU time. CSV retains zero-count brackets, all signed differences, nonpositive counts and unavailable ratios; sequential count subtraction cannot isolate function-body cost or prove additive overhead. Source retains 2,592 admissions, 123,420,672 requests and 165,888 boundaries; shared host, generic verifier extensions/cap 2,048 versus upstream 256. Whole compiled-kernel overhead remains unmeasured. [CSV](results.csv); raw `results/{raw.name}/` (compressed snapshots in `{protocol["raw_backing"]}`), source `{protocol["source_run"]}`.\n')
    for metric, value in dict(functions=27, contrast_cells=len(measurements), signed_block_contrasts=len(measurements)*48*6,
                              new_KVM_boots=0, new_agent_credit_ns=0).items():
        rows.append(dict(kind='count', metric=metric, value=value))
    fields = list(dict.fromkeys(k for row in rows for k in row))
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    data = stream.getvalue().encode()
    if len(data) > 1_000_000:
        raise ValueError('CSV exceeds 1 MB')
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'analysis.md').write_text(text)
    (destination / 'results.csv').write_bytes(data)
    for name, value in [('analysis.md.gz', text.encode()), ('report.csv.gz', data), ('executed-report.py.gz', Path(__file__).read_bytes())]:
        (raw / name).write_bytes(gzip.compress(value))
    print(text, end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    parser.add_argument('--report-dir', type=Path, default=HERE)
    args = parser.parse_args()
    report(args.raw.absolute(), args.report_dir)
