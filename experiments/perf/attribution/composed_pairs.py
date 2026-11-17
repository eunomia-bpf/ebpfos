"""Alternating Native and AOT boots of the composed workload, one pair per repetition.

`composed.py` compares two arms of *one* image: the four components published
against nothing published. That is composition cost. The composition claim
also asks for the composed system *against Native*, which needs the same
four-component workload booted on `inputs/native.bzImage` and on
`inputs/aot.bzImage`, alternating their order so host drift falls on both.

Each pair runs `composed.py` twice, once per image, into its own directory, and
emits one row per syscall mode: the AOT ratio over the Native ratio. A value of
1.000 means publishing four components on the compiled image costs the same as
publishing them on the stock kernel.

usage (heavy group, one job):
  python3 experiments/perf/attribution/composed_pairs.py --tree T --run NAME \
      --pair T/raw/components/.../pair.json [--pairs 4]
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
RUN = ROOT/'experiments/perf/attribution/composed.py'


def one(tree, out, image, pair, args):
    command = ['taskset', '-c', args.cpus, sys.executable, str(RUN),
               '--tree', str(tree), '--run', out.name, '--pair', str(pair),
               '--pairs', str(args.pairs_per_arm), '--hold', args.hold,
               '--image', image]
    if args.kernel_args:
        command += ['--kernel-args', args.kernel_args]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    rows = list(csv.DictReader((tree/'raw'/('composed-perf-' + out.name)/'composed.csv').open()))
    return {row['mode']: float(row['ratio']) for row in rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--pair', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--pairs', type=int, default=4,
                        help='alternating Native/AOT pair count')
    parser.add_argument('--pairs-per-arm', type=int, default=3,
                        help='control/published windows inside one composed run')
    parser.add_argument('--hold', default='poll', choices=('fifo', 'poll', 'sleep'))
    parser.add_argument('--cpus', default='0-3')
    parser.add_argument('--kernel-args', default='')
    args = parser.parse_args()
    tree = args.tree.resolve()
    raw = tree/'raw/attribution'/args.run
    raw.mkdir(parents=True, exist_ok=True)
    record_inputs(tree, raw, args.cpus, extra=(Path(__file__), args.pair))

    per_mode = {}
    rows = []
    for index in range(args.pairs):
        order = ('native', 'aot') if index % 2 == 0 else ('aot', 'native')
        measured = {}
        for image in order:
            out = raw/f'{index:02d}-{image}'
            out.mkdir(parents=True, exist_ok=True)
            measured[image] = one(tree, out, image, args.pair, args)
        for mode, ratio in measured['aot'].items():
            if mode in measured['native'] and measured['native'][mode]:
                per_mode.setdefault(mode, []).append(ratio/measured['native'][mode])
        rows.append(dict(pair=index, order='-'.join(order),
                         **{'native_' + mode: value for mode, value in measured['native'].items()},
                         **{'aot_' + mode: value for mode, value in measured['aot'].items()}))
        with (raw/'pairs.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    summary = []
    for mode, ratios in per_mode.items():
        spread = (statistics.stdev(ratios)/statistics.mean(ratios)
                  if len(ratios) > 1 and statistics.mean(ratios) else None)
        summary.append(dict(mode=mode, composed_over_native=round(statistics.median(ratios), 4),
                            ratio_cv=round(spread, 3) if spread is not None else None,
                            pairs=len(ratios)))
    with (raw/'composed-pairs.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(json.dumps(summary, indent=1))
    for row in summary:
        if row['ratio_cv'] is not None and row['ratio_cv'] > 0.10:
            print('%s: cv %.2f over %d pairs, its median is not resolvable at this spread'
                  % (row['mode'], row['ratio_cv'], row['pairs']), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())