"""Alternating Native and compiled fork runs, one pair per repetition.

Each run boots one image, forks 300,000 empty subshells, and reports the time
per fork. Pairs alternate image order to distribute host drift across arms.
Every QEMU process shares one CPU set; --pin-vcpus also binds each vCPU to
one host CPU. The summary is the median and range over instrumented pairs.

usage (heavy group, one job):
  python3 experiments/perf/attribution/pairs.py --tree T --run NAME [--pairs 10]
"""
import argparse
import csv
import gzip
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.perf.attribution.run import record_inputs  # noqa: E402
RUN = ROOT/'experiments/perf/attribution/run.py'


def one(tree, out, image, cpus, count, pin=False):
    command = ['taskset', '-c', cpus, sys.executable, str(RUN), '--tree', str(tree),
               '--out', str(out), '--image', image, '--workload', 'fork',
               '--count', str(count)]
    if pin:
        command.append('--pin-vcpus')
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    iterations, start, end = gzip.decompress((out/'run/elapsed.gz').read_bytes()).decode().split()
    return (float(end)-float(start))*1e6/int(iterations)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--pairs', type=int, default=10)
    parser.add_argument('--count', type=int, default=300000)
    parser.add_argument('--cpus', default='0-3', help='CPU set every QEMU is pinned to')
    parser.add_argument('--pin-vcpus', action='store_true')
    args = parser.parse_args()
    tree = args.tree.resolve()
    raw = tree/'raw/attribution'/args.run
    record_inputs(tree, raw, args.cpus, extra=(Path(__file__),))
    rows = []
    for pair in range(args.pairs):
        order = ('native', 'aot') if pair % 2 == 0 else ('aot', 'native')
        measured = {}
        for image in order:
            out = raw/f'{pair:02d}-{image}'
            out.mkdir(parents=True, exist_ok=True)
            measured[image] = one(tree, out, image, args.cpus, args.count, args.pin_vcpus)
        rows.append(dict(pair=pair, order='-'.join(order),
                         native_us=measured['native'], aot_us=measured['aot'],
                         ratio=measured['aot']/measured['native']))
        with (raw/'pairs.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(json.dumps(rows[-1]), flush=True)
    ratios = [row['ratio'] for row in rows]
    summary = dict(pairs=len(rows), iterations=args.count, cpus=args.cpus,
                   pin_vcpus=args.pin_vcpus, instrumented=True,
                   native_us_median=statistics.median(row['native_us'] for row in rows),
                   aot_us_median=statistics.median(row['aot_us'] for row in rows),
                   ratio_median=statistics.median(ratios),
                   ratio_min=min(ratios), ratio_max=max(ratios),
                   ratios=ratios)
    (raw/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
