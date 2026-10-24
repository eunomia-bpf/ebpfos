#!/usr/bin/env python3
"""Independent rational readback of signed count contrasts and classifications."""
import argparse
import csv
import gzip
import json
import math
from fractions import Fraction
from pathlib import Path


def rows(path):
    with gzip.open(path, 'rt') as stream:
        return list(csv.DictReader(stream))


def rational_stats(values):
    ordered = sorted(values)
    return {'median': (ordered[23] + ordered[24]) / 2, 'p05': ordered[2], 'p95': ordered[45],
            'nonpositive': sum(v <= 0 for v in ordered)}


def audit(raw, report):
    plan = json.loads(gzip.decompress((raw / 'source/plan.json.gz').read_bytes()))
    with report.open() as stream:
        output = list(csv.DictReader(stream))
    targets = {(r['function'], int(r['copy']), r['arm'], int(r['workers'])): r for r in output if r['kind'] == 'contrast'}
    assert len(targets) == 810
    numeric = flags = snapshots = 0
    evidence = {}
    source = Path(json.loads(gzip.decompress((raw / 'plan.json.gz').read_bytes()))['source_run'])
    overrides_path = source / 'copy-overrides.json.gz'
    overrides = json.loads(gzip.decompress(overrides_path.read_bytes())) if overrides_path.exists() else {}
    for copy in [1, 2]:
        for fixture, function in plan['functions'].items():
            path = raw / 'source' / f'copy-{copy}' / (fixture + '-cases.csv.gz')
            assert path.read_bytes() == (source / overrides.get(str(copy), f'copy-{copy}') / path.name).read_bytes()
            snapshots += 1
            data = {(r['arm'], int(r['block']), int(r['count']), int(r['workers'])): int(r['batch_ns']) for r in rows(path)}
            for population in [1, 2, 4, 8, 16]:
                for arm in ['compiled-a', 'compiled-b', 'compiled-c']:
                    target = targets[function, copy, arm, population]
                    def check(key, expected):
                        nonlocal numeric
                        assert math.isclose(float(target[key]), float(expected), rel_tol=1e-12, abs_tol=1e-10), (key, function, target[key], str(expected))
                        numeric += 1
                    contrasts = {}
                    for label, variant in [('native', 'native'), ('compiled', arm)]:
                        for count in [0, 1, 1024]:
                            values = [Fraction(data[variant, block, count, population]) for block in range(48)]
                            for stat, value in rational_stats(values).items():
                                if stat != 'nonpositive':
                                    check(f'{label}_{count}_batch_{stat}_ns', value)
                        for high, low in [(1, 0), (1024, 0), (1024, 1)]:
                            values = [Fraction(data[variant, b, high, population] - data[variant, b, low, population], population * 128 * (high - low)) for b in range(48)]
                            contrasts[label, high, low] = values
                            for stat, value in rational_stats(values).items():
                                check(f'{label}_{high}_minus_{low}_{stat}' + ('' if stat == 'nonpositive' else '_ns_per_call'), value)
                    native, compiled = contrasts['native', 1024, 1], contrasts['compiled', 1024, 1]
                    available = min(native) > 0
                    positive = min(native + compiled) > 0
                    assert target['paired_ratio_available'] == str(available)
                    assert target['all_positive_contrasts'] == str(positive)
                    flags += 2
                    ratios = rational_stats([c / n for c, n in zip(compiled, native)]) if available else {}
                    for stat in ['median', 'p95']:
                        key = f'contrast_paired_ratio_{stat}'
                        if available:
                            check(key, ratios[stat])
                        else:
                            assert not target[key]
                    full = rational_stats([Fraction(data[arm, b, 1024, population], data['native', b, 1024, population]) for b in range(48)])
                    for stat in ['median', 'p95']:
                        check(f'full_batch_paired_ratio_{stat}', full[stat])
                    evidence[function, copy, arm, population] = available, positive, ratios, full
    counts = 0
    for row in output:
        if row['kind'] not in ['eligibility_count', 'threshold_count']:
            continue
        population = int(row['workers'])
        metric = row['metric']
        expected = 0
        for function in plan['functions'].values():
            group = [evidence[function, c, a, population] for c in [1, 2] for a in ['compiled-a', 'compiled-b', 'compiled-c']]
            if row['kind'] == 'eligibility_count':
                expected += all(x[0 if metric == 'paired_ratio_available' else 1] for x in group)
            elif metric.startswith('contrast_'):
                limit = Fraction(100 + int(row['threshold_percent']), 100)
                expected += all(x[1] and x[2][metric.rsplit('_', 1)[1]] <= limit for x in group)
            else:
                limit = Fraction(100 + int(row['threshold_percent']), 100)
                expected += all(x[3][metric.rsplit('_', 1)[1]] <= limit for x in group)
        assert int(row['value']) == expected, row
        counts += 1
    result = dict(functions=27, contrast_cells=810, independent_Fraction_fields=numeric,
                  ratio_and_positive_flags=flags, threshold_and_eligibility_counts=counts,
                  compressed_timing_snapshots_byte_equal=snapshots, new_KVM_boots=0)
    (raw / 'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()))
    print(json.dumps(result))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    parser.add_argument('--report', type=Path, default=Path(__file__).resolve().parent / 'results.csv')
    args = parser.parse_args()
    audit(args.raw, args.report)
