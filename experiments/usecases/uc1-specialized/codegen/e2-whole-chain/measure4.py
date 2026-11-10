"""E1's compiled-image overhead, re-measured end to end on the current images.

The audit's 1.18 read and 2.11 fork figures came from an earlier cohort. This
ranks the same three workloads on the images the tree holds now: the compiled
image with no policy attached against its own Native image, alternating boots,
reporting the paired median and full range. Nothing is published, so this is
image cost, not selection cost.

Workloads are the unchanged low-level cases: a million hot 64-byte preads on a
tmpfs descriptor, a million hot stats, and one thousand raw fork-to-first-getpid
sequences. Retired instructions are the host-side total over the QEMU tree.

usage: measure4.py --tree TREE --run NAME [dry|pairs|summarize|boot-one]
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[5]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import measure as base
import measure2 as peer

CYCLES = 5
# One command per cell; each writes its own row from the workload.
# syscall-cost is the entry-only case: one million getpid calls and
# nothing else, so its ratio is what a replaced entry costs before any
# body work happens.
CASES = ('file-read', 'file-stat', 'fork-syscall-cost', 'syscall-cost')
ARMS = ('native', 'aot')


def launch():
    lines = ['exec 2>/output/controller.stderr', 'set -e',
             '/bin/busybox ln -s busybox /bin/sh',
             '/bin/busybox mkdir -p /tmp', '/bin/busybox mount -t tmpfs none /tmp',
             'set +e']
    for case in CASES:
        lines.append('/bin/busybox time -v /low-level %s > /output/%s.csv'
                     ' 2> /output/%s.time' % (case, case, case))
        lines.append('echo $? > /output/%s.rc' % case)
    lines += ['/bin/busybox dmesg > /output/dmesg', 'exit 0']
    return chr(10).join(lines) + chr(10)


def image_for(tree, arm):
    return tree / ('inputs/aot.bzImage' if arm == 'aot' else 'inputs/native.bzImage')


ROW = re.compile(r'^([a-z-]+),(\d+),(\d+),(\d+)$', re.M)


def workrow(text, case):
    """The workload prints one `name,checks,value,elapsed` row."""
    found = [row for row in ROW.findall(text) if row[0] == case]
    if len(found) != 1:
        raise ValueError('%s: %d rows for %s' % (text[:80], len(found), case))
    return int(found[0][1]), int(found[0][2]), int(found[0][3])


def collect(out, cycle, arm):
    rows = []
    for case in CASES:
        status = base.gzip.decompress(
            (out / 'guest' / (case + '.rc.gz')).read_bytes()).strip()
        if int(status):
            raise RuntimeError('%s %s exit %s' % (out.name, case, status.decode()))
        text = base.gzip.decompress((out / 'guest' / (case + '.csv.gz')).read_bytes()).decode()
        checks, value, elapsed = workrow(text, case)
        row = dict(cycle=cycle, arm=arm, case=case, checks=checks, value=value,
                   elapsed_ns=elapsed)
        row.update(base.resources(base.gzip.decompress(
            (out / 'guest' / (case + '.time.gz')).read_bytes()).decode()))
        rows.append(row)
    return rows


def boot_one(tree, run, arm, name):
    from tools.kvm_guest import guest
    out = tree / 'raw/specialization/imagecost' / run / name
    out.mkdir(parents=True, exist_ok=True)
    script = launch()
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    (out / 'launch.sh').write_text(script)
    guest(tree / 'raw/specialization/staging' / ('ic-' + name), out, image_for(tree, arm),
          {'low-level': tree / 'inputs/workloads/low-level'}, script, 'guest',
          memory_mib=2048, kernel_args='pti=off', retire_staging=True)
    (out / 'rows.json').write_text(json.dumps(collect(out, int(name.split('-')[0]), arm),
                                             indent=2) + chr(10))
    print(name + ' complete', flush=True)


def boot(tree, raw, out, arm):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.mkdir(exist_ok=True)
    argv = [str(peer.counter(tree, raw)), sys.executable, str(HERE / 'measure4.py'),
            '--tree', str(tree), '--run', out.parent.name,
            '--arm', arm, '--name', out.name, 'boot-one']
    with (out / 'boot.log').open('w') as log:
        log.write(json.dumps(argv) + chr(10))
        log.flush()
        subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True,
                       env=dict(os.environ, INSN_OUT=str(out / 'instructions.txt')))


def pairs(tree, run):
    raw = tree / 'raw/specialization/imagecost' / run
    base.command(raw, 'assets', ['make', '-f', ROOT / 'runtime/measure/Makefile',
                                 'T=' + str(tree), 'all'])
    for cycle in range(CYCLES):
        for index in range(len(ARMS)):
            arm = ARMS[(cycle + index) % len(ARMS)]
            out = raw / ('%02d-%s' % (cycle, arm))
            if (out / 'rows.json').is_file():
                print(out.name + ' reused', flush=True)
                continue
            boot(tree, raw, out, arm)
    rows = []
    for out in sorted(raw.glob('[0-9][0-9]-*')):
        if not (out / 'rows.json').is_file():
            print('incomplete: ' + out.name, flush=True)
            continue
        counted = (out / 'instructions.txt').read_text().strip()
        for row in json.loads((out / 'rows.json').read_text()):
            row['instructions'] = int(counted) if counted.lstrip('-').isdigit() else ''
            rows.append(row)
    with (raw / 'imagecost.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator=chr(10))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(rows=len(rows))), flush=True)


def summarize(tree, run):
    raw = tree / 'raw/specialization/imagecost' / run
    rows = list(csv.DictReader((raw / 'imagecost.csv').open()))
    for row in rows:
        row['elapsed_ns'] = float(row['elapsed_ns'])
        row['cpu_s'] = float(row['user_s']) + float(row['system_s'])
    def per(case, arm, metric):
        grouped = {}
        for row in rows:
            if (row['case'], row['arm']) == (case, arm) and row[metric] != '':
                grouped.setdefault(row['cycle'], []).append(float(row[metric]))
        return {cycle: median(values) for cycle, values in grouped.items()}
    table, paired = [], []
    for case in CASES:
        for arm in ARMS:
            for metric in ('elapsed_ns', 'cpu_s'):
                values = per(case, arm, metric)
                if not values:
                    continue
                table.append(dict(case=case, arm=arm, metric=metric, n=len(values),
                                  median=median(values.values()),
                                  min=min(values.values()), max=max(values.values())))
        for metric in ('elapsed_ns', 'cpu_s'):
            a, b = per(case, 'aot', metric), per(case, 'native', metric)
            ratios = [a[c] / b[c] for c in sorted(a) if c in b and b[c]]
            if not ratios:
                continue
            paired.append(dict(case=case, metric=metric, n=len(ratios),
                               median_ratio=median(ratios), min_ratio=min(ratios),
                               max_ratio=max(ratios),
                               slower_pairs=sum(value > 1 for value in ratios),
                               ratios=' '.join('%.4f' % value for value in ratios)))
    for name, table_rows in (('imagecost-summary.csv', table), ('imagecost-pairs.csv', paired)):
        with (raw / name).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table_rows[0]), lineterminator=chr(10))
            writer.writeheader()
            writer.writerows(table_rows)
        print((raw / name).read_text(), flush=True)


def dry(tree, run):
    facts = dict(run=str(tree / 'raw/specialization/imagecost' / run), cycles=CYCLES, arms={})
    for arm in ARMS:
        image = image_for(tree, arm)
        facts['arms'][arm] = dict(image=str(image), present=image.is_file(),
                                   bytes=image.stat().st_size if image.is_file() else 0)
    script = launch()
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    facts['cases'] = list(CASES)
    facts['launch_lines'] = script.count(chr(10))
    facts['workload'] = str(tree / 'inputs/workloads/low-level')
    facts['workload_present'] = (tree / 'inputs/workloads/low-level').is_file()
    print(json.dumps(facts, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', default=time.strftime('imagecost-%Y%m%d', time.gmtime()))
    parser.add_argument('--arm')
    parser.add_argument('--name')
    parser.add_argument('phase', choices=('dry', 'pairs', 'summarize', 'boot-one'))
    args = parser.parse_args()
    tree = args.tree.resolve()
    {'boot-one': lambda: boot_one(tree, args.run, args.arm, args.name),
     'pairs': lambda: pairs(tree, args.run),
     'summarize': lambda: summarize(tree, args.run),
     'dry': lambda: dry(tree, args.run)}[args.phase]()
