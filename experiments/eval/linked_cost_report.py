#!/usr/bin/env python3
"""Extract observed call spans and ordinary costs from independent cohort boots."""
import argparse
from collections import defaultdict
import csv
import gzip
import io
import json
import math
from pathlib import Path
import statistics
import tarfile


def text(path):
    if path.is_file():
        return gzip.decompress(path.read_bytes()).decode()
    # Guest collection keeps this exact uncompressed member in its existing
    # output archive after the materialized per-file gzip views are retired.
    archive = path.parent.parent / (path.parent.name + '-output.tar.gz')
    with tarfile.open(archive, 'r:gz') as source:
        return source.extractfile('./' + path.name.removesuffix('.gz')).read().decode()


def rows(path):
    return list(csv.DictReader(io.StringIO(text(path))))


def quantile(values, fraction):
    values = sorted(values)
    return values[max(0, math.ceil(len(values) * fraction) - 1)] if values else ''


def median(values):
    return statistics.median(values) if values else ''


def write(path, data):
    assert data, path
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
    assert path.stat().st_size <= 1_000_000, path


def report(raw, output):
    output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(text(raw / 'host-manifest.json.gz'))
    names = {r['function'] for r in manifest}
    assert len(names) == len(manifest)
    arms, jobs, sampling, spans, switches, checks, misses, loads = ([] for _ in range(8))
    distributions, work = defaultdict(list), defaultdict(list)
    outputs = defaultdict(set)
    images = set()
    cohorts = []
    for repetition in sorted(raw.glob('repeat-*')):
        for arm in ['native-plain', 'compiled-plain', 'native-observed', 'compiled-observed']:
            base = repetition / arm
            summary = json.loads(text(base / 'summary.json.gz'))
            command = json.loads(text(repetition / (arm + '-command.json.gz')))
            assert int(text(base / 'controller.rc.gz')) == summary['errors'] == 0
            assert summary['functions'] == len(names)
            assert text(base / 'clock-before.gz').strip() == text(base / 'clock-after.gz').strip() == 'tsc'
            images.add(command['image_sha256'])
            prefix = dict(repetition=repetition.name, arm=arm)
            coverage = rows(base / 'coverage.csv.gz')
            assert {r['function'] for r in coverage} == names
            cohorts.extend(dict(**prefix, **r) for r in coverage)
            body_loads = rows(base / 'loads.csv.gz')
            assert all(r['rc'] == '0' for r in body_loads)
            assert len(body_loads) == (0 if summary['native'] else 2 * len(names))
            loads.extend(dict(**prefix, **r) for r in body_loads)
            entry_checks = rows(base / 'entry-bytes.csv.gz')
            assert all(r['matched'] == '1' for r in entry_checks)
            safety = rows(base / 'checks.csv.gz')
            assert all(r['passed'] == '1' for r in safety)
            checks.extend(dict(**prefix, **r) for r in safety)
            loss = rows(base / 'observer-misses.csv.gz')
            misses.extend(dict(**prefix, **r) for r in loss)
            samples = rows(base / 'spans.csv.gz')
            cells = {}
            for row in samples:
                key = (row['function'], row['version'], row['cpu'])
                totals = {k: row[k] for k in ['function', 'version', 'cpu', 'entries', 'total',
                          'omitted', 'unpaired', 'migrated', 'switched', 'entry_lost']}
                assert key not in cells or cells[key] == totals
                cells[key] = totals
                if row['ns']:
                    distributions[(repetition.name, arm, row['function'], row['version'])].append(int(row['ns']))
            sampling.extend(dict(**prefix, **r) for r in cells.values())
            workload = rows(base / 'workloads.csv.gz')
            assert len(workload) == 32 and all(r['rc'] == '0' for r in workload)
            for row in workload:
                assert int(row['end_ns']) - int(row['begin_ns']) == int(row['duration_ns'])
                jobs.append(dict(**prefix, **row))
                work[(repetition.name, arm, row['workload'], row['version'])].append(int(row['duration_ns']))
                outputs[row['workload']].add(text(base / ('work-' + row['sequence'] + '-' + row['workload'] + '.log.gz')))
            switches.extend(dict(**prefix, **r) for r in rows(base / 'switch.csv.gz'))
            arms.append(dict(**prefix, selected_functions=len(names), installed=0 if summary['native'] else len(names),
                             controller_errors=summary['errors'], healthy_body_loads=len(body_loads),
                             entry_byte_checks=len(entry_checks), passed_checks=len(safety), jobs=len(workload),
                             span_samples=sum(bool(r['ns']) for r in samples),
                             observer_recursion_misses=sum(int(r['recursion_misses']) for r in loss),
                             image_sha256=command['image_sha256']))
    assert arms and len(images) == 1 and all(len(values) == 1 for values in outputs.values())
    selected = {r['function'] for r in cohorts if r['observed_selection'] == '1'}
    for repetition in sorted({r['repetition'] for r in arms}):
        for function in sorted(selected):
            for version in ['0', '1', '2']:
                arm = 'native-observed' if version == '0' else 'compiled-observed'
                values = distributions[(repetition, arm, function, version)]
                spans.append(dict(repetition=repetition, arm=arm, function=function, version=version,
                                  samples=len(values), median_ns=median(values), p99_ns=quantile(values, .99),
                                  max_ns=max(values) if values else ''))
    comparisons = []
    by_cell = {(r['repetition'], r['function'], r['version']): r for r in spans}
    for row in spans:
        if row['version'] == '0':
            continue
        native = by_cell[(row['repetition'], row['function'], '0')]
        priced = bool(native['samples'] and row['samples'])
        comparisons.append(dict(repetition=row['repetition'], function=row['function'], version=row['version'],
                                native_samples=native['samples'], compiled_samples=row['samples'],
                                native_median_ns=native['median_ns'], compiled_median_ns=row['median_ns'],
                                median_difference_ns=row['median_ns'] - native['median_ns'] if priced else '',
                                native_p99_ns=native['p99_ns'], compiled_p99_ns=row['p99_ns'],
                                native_max_ns=native['max_ns'], compiled_max_ns=row['max_ns'],
                                same_inputs_paired=False, isolated_binding_cost_measured=False))
    job_costs = []
    for (repetition, arm, job, version), values in sorted(work.items()):
        native = work[(repetition, 'native-' + arm.split('-')[1], job, '0')]
        job_costs.append(dict(repetition=repetition, arm=arm, workload=job, version=version,
                              samples=len(values), median_ns=median(values), min_ns=min(values), max_ns=max(values),
                              native_median_ns=median(native), ratio_to_native=median(values) / median(native)))
    summary = dict(guests=len(arms), selected_functions=len(names), sampled_selection=len(selected),
                   jobs=len(jobs), healthy_body_loads=len(loads), entry_byte_checks=sum(r['entry_byte_checks'] for r in arms),
                   passed_checks=len(checks), retained_spans=sum(r['span_samples'] for r in arms),
                   observer_recursion_misses=sum(r['observer_recursion_misses'] for r in arms),
                   functions_with_native_and_compiled_samples=len({r['function'] for r in comparisons if r['median_difference_ns'] != ''}),
                   isolated_binding_cost_measured=False, new_links=0, source_admission_credit=0)
    for name, data in [('arms.csv', arms), ('workloads.csv', jobs), ('sampling.csv', sampling),
                       ('per-call.csv', spans), ('span-comparisons.csv', comparisons), ('job-costs.csv', job_costs),
                       ('switches.csv', switches), ('checks.csv', checks), ('loads.csv', loads),
                       ('observer-loss.csv', misses), ('membership.csv', cohorts),
                       ('counts.csv', [dict(metric=k, value=v) for k, v in summary.items()])]:
        write(output / name, data)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(report(args.raw, args.out), indent=2))


if __name__ == '__main__':
    main()
