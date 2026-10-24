#!/usr/bin/env python3
"""Check worker CPU sums and independently recompute CPU and wall comparisons."""
import argparse
import csv
import gzip
import importlib.util
import json
import math
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent


def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def table(path):
    return list(csv.DictReader(gzip.open(path, 'rt')))


def median(values):
    values = sorted(values)
    return F(values[len(values)//2]+values[(len(values)-1)//2], 2)


def quantile(values, name):
    values = sorted(values)
    return median(values) if name == 'median' else values[math.ceil(len(values)*{'p05': .05, 'p95': .95}[name])-1]


def audit(raw):
    # Existing independent readback checks all original wall statistics, worker
    # placement/output, unchanged input objects, JIT calls and closed archive.
    shared = HERE.parent/'witnessed-large-call-scale-20261022/audit.py'
    spec = importlib.util.spec_from_file_location('cpu_study_wall_audit', shared)
    wall = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wall)
    wall_proof = wall.audit(raw)
    (raw/'wall-independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(wall_proof).encode()))
    (raw/'executed-wall-audit.py.gz').write_bytes(gzip.compress(shared.read_bytes()))
    plan = record(raw/'plan.json.gz')
    rows = table(raw/'report.csv.gz')
    prices = {}
    groups = workers = zeros = numeric = flags = thresholds = clocks = 0
    for copy in [1, 2]:
        for fixture in plan['functions']:
            guest = raw/f'copy-{copy}'
            cases = table(guest/(fixture+'-cases.csv.gz'))
            by_key = {(r['arm'], int(r['block']), int(r['count']), int(r['workers'])): r for r in cases}
            assert len(by_key) == len(cases) == 1536
            worker_cpu = {}
            for r in table(guest/(fixture+'-workers.csv.gz')):
                key = r['arm'], int(r['block']), int(r['count']), int(r['workers'])
                value = int(r['cpu_ns'])
                assert value >= 0
                zeros += value == 0
                worker_cpu.setdefault(key, []).append(value)
                workers += 1
            assert set(worker_cpu) == set(by_key)
            for key, values in worker_cpu.items():
                assert len(values) == key[3]
                assert sum(values) == int(by_key[key]['cpu_total_ns'])
                assert max(values) == int(by_key[key]['cpu_max_ns'])
                groups += 1
            metadata = table(guest/(fixture+'-cpu-clock.csv.gz'))
            assert len(metadata) == 1 and metadata[0]['counter'] == 'PERF_COUNT_SW_TASK_CLOCK'
            assert metadata[0]['unit'] == 'ns' and metadata[0]['sampling'] == '0'
            clocks += 1
            for arm in plan['arms']:
                for population in [8, 16]:
                    for count in [0, 1, 1024, 16384]:
                        cpu = [int(by_key[arm, b, count, population]['cpu_total_ns']) for b in range(48)]
                        native = [int(by_key['native', b, count, population]['cpu_total_ns']) for b in range(48)]
                        elapsed = [int(by_key[arm, b, count, population]['batch_ns']) for b in range(48)]
                        expected = dict(cpu_zero_workers=sum(v == 0 for b in range(48)for v in worker_cpu[arm,b,count,population]),cpu_total_median_ns=median(cpu),
                                        cpu_per_wall_median=median([F(c, w) for c, w in zip(cpu, elapsed)]))
                        ratios = [F(c, n) for c, n in zip(cpu, native)]
                        expected.update({'cpu_native_ratio_'+s: quantile(ratios, s) for s in ['median', 'p05', 'p95']})
                        if count > 1:
                            req = population*16
                            one = [int(by_key[arm, b, 1, population]['cpu_total_ns']) for b in range(48)]
                            native_one = [int(by_key['native', b, 1, population]['cpu_total_ns']) for b in range(48)]
                            zero = [int(by_key[arm, b, 0, population]['cpu_total_ns']) for b in range(48)]
                            delta = [c-z for c, z in zip(cpu, one)]
                            ndelta = [c-z for c, z in zip(native, native_one)]
                            expected.update(cpu_ns_per_call_median=median([F(c, req*count) for c in cpu]),
                                            cpu_zero_fraction_median=median([F(z, c) for z, c in zip(zero, cpu)]),
                                            cpu_positive_blocks=sum(d > 0 for d in delta),
                                            cpu_native_positive_blocks=sum(d > 0 for d in ndelta))
                            expected.update({'cpu_extra_call_'+s+'_ns': quantile([F(d, req*(count-1)) for d in delta], s) for s in ['median', 'p05', 'p95']})
                            if min(ndelta) > 0:
                                expected['cpu_extra_native_ratio_median'] = median([F(d, n) for d, n in zip(delta, ndelta)])
                        prices[fixture, copy, arm, population, count] = expected
    for r in rows:
        if r['kind'] == 'batch':
            expected = prices[r['fixture'], int(r['copy']), r['arm'], int(r['workers']), int(r['calls'])]
            for key, value in expected.items():
                assert float(r[key]) == float(value), (r['function'], key, r[key], value)
                numeric += 1
            if 'cpu_extra_native_ratio_median' not in expected:
                assert not r.get('cpu_extra_native_ratio_median')
                flags += 1
        elif r['kind'] == 'cpu_threshold':
            population, count = int(r['workers']), int(r['calls'])
            limit = F(100+int(r['threshold_percent']), 100)
            expected = sum(all(prices[fixture, copy, arm, population, count][r['metric']] <= limit
                               for copy in [1, 2] for arm in ['compiled-a', 'compiled-b', 'compiled-c'])
                           for fixture in plan['functions'])
            assert int(r['value']) == expected
            thresholds += 1
    assert (workers, groups, clocks, thresholds, len(prices)) == (995328, 82944, 54, 24, 1728)
    proof = dict(wall_proof, CPU_sum_max_groups=groups, worker_CPU_readings=workers, positive_worker_CPU_readings=workers-zeros,zero_worker_CPU_readings=zeros,
                 independent_CPU_Fraction_fields=numeric, unavailable_contrast_flags=flags,
                 independent_CPU_thresholds=thresholds, process_task_clock_records=clocks)
    (raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()))
    (raw/'executed-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps(proof), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('raw', type=Path)
    args = parser.parse_args()
    audit(args.raw.absolute())
