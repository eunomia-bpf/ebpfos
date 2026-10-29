"""L8b capability-labelled microbenchmarks and concurrent read(2) controls."""
import argparse
import csv
import gzip
import io
import os
from pathlib import Path
import statistics
import subprocess
import sys

from tools.eval.ptview import ARMS

FIELDS = ('run', 'pti_requested', 'kind', 'mode', 'arm', 'container', 'verdict',
          'pcid', 'invpcid', 'pcide', 'pti', 'la57', 'checks', 'iterations',
          'ns_per_iteration', 'tsc_ticks_per_pair', 'dtlb_misses_per_pair',
          'itlb_misses_per_pair', 'dtlb_errno', 'itlb_errno', 'cpu_ns_per_iteration',
          'boundary_probe_ticks', 'instruction_probe_ticks', 'data_probe_ticks', 'raw')


def read(directory, name):
    return gzip.decompress((directory / (name + '.gz')).read_bytes()).decode()


def table(directory, name):
    return list(csv.DictReader(io.StringIO(read(directory, name))))


def median(rows, key, denominator):
    return f'{statistics.median(int(r[key]) / denominator for r in rows):.6f}'


def extract(raw, destination, pti):
    records = []
    for mode in ('native', 'views', 'whole-native', 'whole-views'):
        directory = raw / mode
        whole = mode.startswith('whole-')
        record = dict(run=raw.name, pti_requested=pti, mode=mode,
                      kind='read' if whole else 'micro', verdict='failed', raw=str(directory))
        try:
            record.update({k: v for k, v in table(directory, 'capabilities.csv')[0].items()
                           if k in ('pcid', 'invpcid', 'pcide', 'pti', 'la57')})
            assert record['pti'] == str(int(pti == 'on'))
            assert all(read(directory, phase + '.rc').strip() == '0'
                       for phase in ('lower', 'insmod', 'controller', 'rmmod'))
            names = ['checks.csv', 'read-checks-0.csv', 'read-checks-1.csv'] if whole else (
                ['checks.csv'] if mode == 'native' else ['checks.csv', 'checks-0.csv', 'checks-1.csv'])
            checks = [row for name in names for row in table(directory, name)]
            record['checks'] = len(checks)
            assert checks and all(row['passed'] == '1' for row in checks)
            verdict = 'pass_pcid' if all(record[k] == '1' for k in ('pcid', 'invpcid', 'pcide')) else 'pass_without_pcid'
            if whole:
                rows = table(directory, 'read-cost.csv')
                for container in ('0', '1'):
                    trials = [row for row in rows if row['container'] == container]
                    assert len(trials) == 12
                    result = dict(record, container=container, verdict=verdict, iterations=10000,
                                  arm='selected' if trials[0]['selected'] == '1' else 'native')
                    result['ns_per_iteration'] = median(trials, 'ns', 10000)
                    result['cpu_ns_per_iteration'] = median(trials, 'cpu_ns', 10000)
                    records.append(result)
            else:
                rows = table(directory, 'cost-0.csv')
                if mode == 'views':
                    rows += table(directory, 'cost-1.csv')
                for arm in sorted({int(row['arm']) for row in rows}):
                    trials = [row for row in rows if int(row['arm']) == arm]
                    assert len(trials) == 24
                    result = dict(record, arm=ARMS[arm], verdict=verdict, iterations=10000)
                    result['ns_per_iteration'] = median(trials, 'ns', 10000)
                    result['tsc_ticks_per_pair'] = median(trials, 'cycles', 10000)
                    for kind in ('dtlb', 'itlb'):
                        errors = sorted({int(r[kind + '_error']) for r in trials})
                        result[kind + '_errno'] = ';'.join(map(str, errors))
                        if errors == [0]:
                            result[kind + '_misses_per_pair'] = median(trials, kind, 10000)
                    for source, target in (('boundary_cycles', 'boundary_probe_ticks'),
                                           ('instruction_probe_cycles', 'instruction_probe_ticks'),
                                           ('data_probe_cycles', 'data_probe_ticks')):
                        result[target] = median(trials, source, 1000)
                    records.append(result)
        except (AssertionError, FileNotFoundError, IndexError):
            records.append(record)
    destination.parent.mkdir(parents=True, exist_ok=True)
    header = not destination.exists() or not destination.stat().st_size
    with destination.open('a', newline='') as stream:
        writer = csv.DictWriter(stream, FIELDS, lineterminator='\n')
        if header:
            writer.writeheader()
        writer.writerows(records)
    return all(record['verdict'] != 'failed' for record in records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', required=True, type=Path)
    parser.add_argument('--raw', required=True, type=Path)
    parser.add_argument('--pti', required=True, choices=('on', 'off'))
    parser.add_argument('--cpu', default='host,pcid=on,invpcid=on')
    parser.add_argument('--csv', type=Path, default=Path('experiments/v-linking/l8-pcid/results.csv'))
    parser.add_argument('--extract-only', action='store_true')
    args = parser.parse_args()
    status = 0
    if not args.extract_only:
        args.raw.mkdir(parents=True, exist_ok=True)
        environment = dict(os.environ, EBPFOS_PTVIEW_INPUTS=str(args.inputs.resolve()),
                           EBPFOS_PTVIEW_WHOLE='1', EBPFOS_PTVIEW_PTI=args.pti,
                           EBPFOS_PTVIEW_CPU=args.cpu)
        with (args.raw / 'pytest.log').open('w') as log:
            status = subprocess.run([sys.executable, '-m', 'pytest', '-q', '--guest',
                                     '--kernel-image=' + str(args.inputs / 'bzImage'),
                                     '--guest-results=' + str(args.raw),
                                     'runtime/tests/test_ptview_kvm.py'], env=environment,
                                    stdout=log, stderr=subprocess.STDOUT).returncode
    good = extract(args.raw, args.csv, args.pti)
    return status or (0 if good else 1)


if __name__ == '__main__':
    raise SystemExit(main())
