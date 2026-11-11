"""Wall time against CPU use of a tree run, from the sampler's cpu.log.

tree_steps.sh appends "epoch cpu user nice system idle iowait irq softirq steal"
every 5 s. The stages of the pipeline end at known products; the time between two
consecutive product times is one stage, and its mean busy cores (busy jiffies over
wall time, 100 jiffies a second per core) say whether it used the machine.
usage: python3 -m tools.aot.step_profile TREE CPU_LOG [--first EPOCH]
"""
import argparse
from pathlib import Path

PRODUCTS = ['build/vmlinux', 'inputs/native.vmlinux', 'inputs/linked-ir.bc', 'inputs/native-readers.bc',
            'inputs/link.json', 'features.stamp', 'units/compilation.json', 'inputs/percpu-layout.tsv',
            'inputs/native.btf', 'raw/native-entry-roles.stamp', 'raw/bindings.stamp', 'inputs/prepared',
            'inputs/export', 'inputs/tiers.csv', 'inputs/aot.vmlinux', 'inputs/measurement.json',
            'inputs/components/components.csv', 'inputs/components-view/components.csv']


def samples(path):
    rows = []
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if len(parts) >= 9 and parts[1] == 'cpu':
            values = list(map(int, parts[2:10]))
            rows.append((int(parts[0]), sum(values) - values[3] - values[4], sum(values)))
    return rows


def window(rows, begin, end):
    inside = [row for row in rows if begin <= row[0] <= end]
    if len(inside) < 2:
        return None
    wall = inside[-1][0] - inside[0][0]
    return wall, (inside[-1][1] - inside[0][1]) / 100 / max(wall, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    parser.add_argument('cpu_log', type=Path)
    parser.add_argument('--first', type=int)
    args = parser.parse_args()
    rows = samples(args.cpu_log)
    start = args.first or rows[0][0]
    marks = sorted((int((args.tree/name).stat().st_mtime), name) for name in PRODUCTS
                   if (args.tree/name).exists() and int((args.tree/name).stat().st_mtime) >= start)
    previous = start
    print('stage_end\twall_s\tbusy_cores')
    for when, name in marks:
        result = window(rows, previous, when)
        if result:
            print('%s\t%d\t%.1f' % (name, result[0], result[1]))
        previous = when
    result = window(rows, start, rows[-1][0])
    print('run\t%d\t%.1f' % result)


if __name__ == '__main__':
    main()
