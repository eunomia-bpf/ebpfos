"""Pick the sample units for the lowering-speed profile and copy their inputs.

usage: python3 experiments/lowering-speed/select_units.py [--tree TREE] [--random N [--seed S --name FILE]]
Writes samples.tsv (committed) and copies each unit's types and
kernel-globals stage inputs, plus the tree's own outputs of both stages, into
inputs/NAME/ (scratch, ignored by git). Categories go by the function's name;
each takes the units at four size quantiles, then the overall smallest and
largest units are added. The choice is deterministic for a given tree.
--random N instead writes random.tsv (or --name): N units drawn uniformly
(--seed, default 0), for estimating the whole-tree average. --copy LIST...
only copies the current inputs of the units the given lists name.
"""
import argparse
import json
import random
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATEGORIES = [
    ('network', r'^(tcp|udp|ip|ipv6|inet|sk|skb|sock|netlink|dev_|neigh|nf_|xfrm|rtnl|napi|net)'),
    ('filesystem', r'^(ext4|vfs|d_|dput|dentry|inode|iput|filemap|generic_file|proc_|seq_|kernfs|sysfs|path_|file_|fat_)'),
    ('memory', r'^(page|folio|vma|mm_|kmem|kmalloc|alloc_|free_|slab|vmalloc|__alloc|mmap|do_mmap|shmem)'),
    ('core', r'^(sched|task|wake|try_to_wake|cgroup|cpu|rcu|timer|hrtimer|irq|workqueue|queue_work)'),
    ('bpf-trace', r'^(bpf|trace|perf)'),
    ('drivers-lib', r'^(blk|bio|crypto|scsi|pci|usb|tty|drm|acpi|string|str|kstr)'),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tree', type=Path, default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--random', type=int)
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--name', default='random.tsv')
    parser.add_argument('--copy', type=Path, nargs='+', help='only copy the current inputs of the units these lists name')
    args = parser.parse_args()
    units = args.tree/'units'
    if args.copy:
        names = sorted({line.split('\t')[0] for path in args.copy
                        for line in path.read_text().splitlines()[1:] if line})
        for name in names:
            copy_inputs(units, name)
        print(len(names), 'units copied')
        return
    rows = []
    for entry in json.loads((args.tree/'src/index.json').read_text()):
        unit = units/entry['name']
        try:
            ready = all(json.loads((unit/(stage+'.json')).read_text())['stage'] == 'ready'
                        for stage in ('types', 'kernel-globals'))
            sizes = (unit/'refine.bc').stat().st_size, (unit/'constant-data.bc').stat().st_size
        except (OSError, ValueError, KeyError):
            continue
        if ready:
            rows.append((entry['name'], entry['function'], *sizes))
    chosen = {}
    if args.random:
        for row in random.Random(args.seed).sample(sorted(rows), args.random):
            chosen[row[0]] = ('random', row)
    for category, pattern in ([] if args.random else CATEGORIES):
        matching = sorted((row for row in rows if re.match(pattern, row[1]) and row[0] not in chosen),
                          key=lambda row: (row[2], row[0]))
        for quantile in (0.25, 0.5, 0.75, 0.95):
            if matching:
                row = matching[min(len(matching)-1, int(quantile*len(matching)))]
                chosen.setdefault(row[0], (category, row))
    by_size = sorted(rows, key=lambda row: (row[2], row[0]))
    for label, picks in (() if args.random else (('smallest', by_size[:2]), ('largest', by_size[::-1][:4]))):
        for row in picks:
            chosen.setdefault(row[0], (label, row))
    lines = ['name\tfunction\tcategory\trefine_bytes\tconstant_data_bytes']
    for name, (category, row) in sorted(chosen.items(), key=lambda item: (item[1][0], item[1][1][2])):
        lines.append('\t'.join([name, row[1], category, str(row[2]), str(row[3])]))
        copy_inputs(units, name)
    (HERE/(args.name if args.random else 'samples.tsv')).write_text('\n'.join(lines)+'\n')
    print(len(rows), 'ready units,', len(chosen), 'chosen')


def copy_inputs(units, name):
    target = HERE/'inputs'/name
    target.mkdir(parents=True, exist_ok=True)
    for stage in ('refine', 'constant-data', 'types', 'kernel-globals'):
        shutil.copyfile(units/name/(stage+'.bc'),
                        target/((stage if stage in ('refine', 'constant-data') else 'tree.'+stage)+'.bc'))


if __name__ == '__main__':
    main()
