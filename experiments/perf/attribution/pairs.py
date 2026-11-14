"""Alternating Native and compiled fork runs, one pair per repetition.

Each run boots one image, forks 300,000 empty subshells, and reports the time
per fork. Pairs alternate image order, so a slow drift of the host affects both
arms equally, and every QEMU process is pinned to the same CPU set so neither
arm migrates. The summary is the median and range over pairs.

usage (heavy group, one job):
  python3 experiments/perf/attribution/pairs.py --tree T --run NAME [--pairs 10]
"""
import argparse
import csv
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.perf.attribution.run import record_inputs  # noqa: E402
RUN = ROOT/'experiments/perf/attribution/run.py'


def one(tree, out, image, cpus, count):
    command = ['taskset', '-c', cpus, sys.executable, str(RUN), '--tree', str(tree),
               '--out', str(out), '--image', image, '--workload', 'fork',
               '--count', str(count)]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    text = (out/'elapsed.txt').read_text().split()
    # "300000 iterations in 36.56 s: 121.87 us each"
    return float(text[5])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--pairs', type=int, default=10)
    parser.add_argument('--count', type=int, default=300000)
    parser.add_argument('--cpus', default='0-3', help='CPU set every QEMU is pinned to')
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
            measured[image] = one(tree, out, image, args.cpus, args.count)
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
                   native_us_median=statistics.median(row['native_us'] for row in rows),
                   aot_us_median=statistics.median(row['aot_us'] for row in rows),
                   ratio_median=statistics.median(ratios),
                   ratio_min=min(ratios), ratio_max=max(ratios),
                   ratios=ratios)
    (raw/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()