"""Alternating Native and AOT boots of the composed workload, one pair per repetition.

`composed.py` compares two arms of *one* image: the four components published
against nothing published. That is composition cost. The composition claim
also asks for the composed system *against Native*, which needs the same
four-component workload booted on `inputs/native.bzImage` and on
`inputs/aot.bzImage`, alternating their order so host drift falls on both.

Each pair runs `composed.py` twice, once per image, into its own directory, and
emits one row per syscall mode with four figures, from the absolute times the
inner run records:

  composed_over_native      AOT time with the four components published, over
                            Native time with nothing published -- the claim's
                            ratio. 1.000 means the composed system runs like
                            the stock kernel on this workload.
  composition_cost_aot      AOT published over AOT control: what publishing
                            costs inside the compiled image.
  composition_cost_native   Native published over Native control: what the same
                            publication costs on the stock kernel.
  image_cost                AOT control over Native control: the compiled
                            image against the stock one, nothing published.

`composed.py` alone reports only the second figure, which is why the pair shell
divides absolute times rather than one run's ratios.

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
    # Windows carry one row per pair, arm and mode, so every figure below is a
    # median of per-pair ratios rather than a ratio of two medians.
    windows = {}
    for row in csv.DictReader((tree/'raw'/('composed-perf-' + out.name)/'windows.csv').open()):
        windows.setdefault(row['mode'], {'control': [], 'published': []})
        windows[row['mode']][row['arm']].append(float(row['nanoseconds']))
    return {mode: arms for mode, arms in windows.items()
            if arms['control'] and arms['published']}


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
        for mode, aot in measured['aot'].items():
            if mode not in measured['native']:
                continue
            native = measured['native'][mode]
            aot_control = statistics.median(aot['control'])
            aot_published = statistics.median(aot['published'])
            native_control = statistics.median(native['control'])
            native_published = statistics.median(native['published'])
            if not (aot_control and aot_published and native_control and native_published):
                continue
            # The claim's ratio: the composed system (AOT with four components
            # published) against plain Native on the same workload.
            per_mode.setdefault(mode, []).append(dict(
                composed_over_native=aot_published/native_control,
                composition_cost_aot=aot_published/aot_control,
                composition_cost_native=native_published/native_control,
                image_cost=aot_control/native_control,
                native_ns=native_control, aot_ns=aot_control))
        rows.append(dict(pair=index, order='-'.join(order),
                         **{'native_control_' + mode: round(statistics.median(arms['control']), 1)
                            for mode, arms in measured['native'].items()},
                         **{'aot_published_' + mode: round(statistics.median(arms['published']), 1)
                            for mode, arms in measured['aot'].items()}))
        with (raw/'pairs.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    summary = []
    for mode, samples in per_mode.items():
        row = dict(mode=mode)
        for key in ('composed_over_native', 'composition_cost_aot',
                    'composition_cost_native', 'image_cost', 'native_ns', 'aot_ns'):
            values = [sample[key] for sample in samples]
            spread = (statistics.stdev(values)/statistics.mean(values)
                      if len(values) > 1 and statistics.mean(values) else None)
            row[key] = round(statistics.median(values), 4)
            row[key + '_cv'] = round(spread, 3) if spread is not None else None
        row['pairs'] = len(samples)
        summary.append(row)
    with (raw/'composed-pairs.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(json.dumps(summary, indent=1))
    for row in summary:
        for key in ('composed_over_native', 'composition_cost_aot', 'image_cost'):
            if row[key + '_cv'] is not None and row[key + '_cv'] > 0.10:
                print('%s %s: cv %.2f over %d pairs, its median is not resolvable at this spread'
                      % (row['mode'], key, row[key + '_cv'], row['pairs']), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())