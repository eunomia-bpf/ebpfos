"""Run and extract the focused L8 KVM comparison; raw output stays in results/."""
import argparse
import csv
import gzip
import io
from pathlib import Path
import statistics
import subprocess
import sys


FIELDS = ('run', 'mode', 'arm', 'verdict', 'checks', 'iterations', 'ns_per_pair',
          'tsc_cycles_per_pair', 'boundary_probe_cycles', 'instruction_probe_cycles',
          'data_probe_cycles', 'dtlb_misses_per_pair', 'itlb_misses_per_pair',
          'dtlb_errno', 'itlb_errno', 'raw')
ARMS = {0: 'native', 1: 'l6_owner_handoff', 2: 'view_switch', 3: 'same_view'}


def read(directory, name):
    return gzip.decompress((directory / (name + '.gz')).read_bytes()).decode()


def extract(raw, destination):
    rows = []
    for mode in ('native', 'views'):
        directory = raw / mode
        row = dict(run=raw.name, mode=mode, verdict='failed', raw=str(directory))
        try:
            assert all(read(directory, phase + '.rc').strip() == '0'
                       for phase in ('lower', 'insmod', 'controller', 'rmmod'))
            checks = []
            for name in (['checks.csv'] if mode == 'native' else
                         ['checks.csv', 'checks-0.csv', 'checks-1.csv']):
                checks.extend(csv.DictReader(io.StringIO(read(directory, name))))
            row['checks'] = len(checks)
            assert checks and all(item['passed'] == '1' for item in checks)
            costs = list(csv.DictReader(io.StringIO(read(directory, 'cost-0.csv'))))
            if mode == 'views':
                costs.extend(csv.DictReader(io.StringIO(read(directory, 'cost-1.csv'))))
            for arm in sorted({int(item['arm']) for item in costs}):
                trials = [item for item in costs if int(item['arm']) == arm]
                record = dict(row, arm=ARMS[arm], verdict='pass', iterations=trials[0]['iterations'])
                for source, target, divisor in (
                        ('ns', 'ns_per_pair', int(trials[0]['iterations'])),
                        ('cycles', 'tsc_cycles_per_pair', int(trials[0]['iterations'])),
                        ('boundary_cycles', 'boundary_probe_cycles', 1000),
                        ('instruction_probe_cycles', 'instruction_probe_cycles', 1000),
                        ('data_probe_cycles', 'data_probe_cycles', 1000)):
                    record[target] = f'{statistics.median(int(t[source]) / divisor for t in trials):.6f}'
                for kind in ('dtlb', 'itlb'):
                    errors = sorted({int(t[kind + '_error']) for t in trials})
                    record[kind + '_errno'] = ';'.join(map(str, errors))
                    if errors == [0]:
                        record[kind + '_misses_per_pair'] = f'{statistics.median(int(t[kind]) / int(t["iterations"]) for t in trials):.6f}'
                rows.append(record)
        except (AssertionError, FileNotFoundError):
            rows.append(row)
    destination.parent.mkdir(parents=True, exist_ok=True)
    header = not destination.exists() or not destination.stat().st_size
    with destination.open('a', newline='') as stream:
        writer = csv.DictWriter(stream, FIELDS, lineterminator="\n")
        if header:
            writer.writeheader()
        writer.writerows(rows)
    return all(row['verdict'] == 'pass' for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--csv', type=Path, default=Path('experiments/v-linking/l8/results.csv'))
    parser.add_argument('--extract-only', action='store_true')
    args = parser.parse_args()
    status = 0
    if not args.extract_only:
        import os
        environment = dict(os.environ, EBPFOS_PTVIEW_INPUTS=str(args.inputs.resolve()))
        args.raw.mkdir(parents=True, exist_ok=True)
        with (args.raw / 'pytest.log').open('w') as log:
            status = subprocess.run([sys.executable, '-m', 'pytest', '-q', '--guest',
                                     '--kernel-image=' + str(args.inputs / 'bzImage'),
                                     '--guest-results=' + str(args.raw),
                                     'runtime/tests/test_ptview_kvm.py'],
                                    env=environment, stdout=log, stderr=subprocess.STDOUT).returncode
    good = extract(args.raw, args.csv)
    return status or (0 if good else 1)


if __name__ == '__main__':
    raise SystemExit(main())
