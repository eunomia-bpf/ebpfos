"""Per file with an unchanged peer: the assumed file and a file outside it.

Both handles in the earlier selection run were tmpfs, so the recorded
file-operations assumption held for both and the file scope was not separated.
Here each process reads two files with the same loop: one on the tmpfs whose
operations table the assumption names, and one on an ordinary ext4 image with a
different f_op. The selected child runs inside the cgroup under the published
rule; its peer runs outside it at the same time and keeps the original path.

That gives four cells in one boot, and two questions:

  selected tmpfs  against peer tmpfs   the body on the file the assumption names
  selected disk   against peer disk    the same body on a file outside it

The workload byte-checks the tmpfs reads and length-checks the disk reads, so a
body that served the disk handle through the tmpfs read path still has to
return the right bytes.

usage: measure3.py --tree TREE --run NAME [dry|pairs|summarize|boot-one]
"""
import argparse
import csv
import gzip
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

CYCLES = 3
REPS = 2
ARMS = ('stock', 'generic', 'specialized')
PAIR = re.compile(r'^file-read-pair,(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)$', re.M)


def launch(arm):
    work = '/bin/busybox time -v /low-level file-read-pair /data/payload'
    loader = ('/image-link --result /output/publication-%d.json --jit-metadata'
              ' --cgroup /sys/fs/cgroup/selected /candidate/image.tsv -- ')
    lines = ['exec 2>/output/controller.stderr', 'set -e',
             '/bin/busybox ln -s busybox /bin/sh',
             '/bin/busybox mkdir -p /tmp /sys/fs/cgroup /data',
             '/bin/busybox mount -t tmpfs none /tmp',
             '/bin/busybox mount -t cgroup2 none /sys/fs/cgroup',
             '/bin/busybox mount -t ext4 -o ro /dev/vda /data',
             '/bin/busybox mkdir /sys/fs/cgroup/selected', 'set +e']
    for stage in ('before', 'after'):
        lines.append('%s > /output/%s.csv 2> /output/%s.time' % (work, stage, stage))
        lines.append('echo $? > /output/%s.rc' % stage)
    for rep in range(REPS):
        lines.append('%s > /output/peer-%d.csv 2> /output/peer-%d.time &' % (work, rep, rep))
        lines.append('peer=$!')
        if arm in ('specialized', 'generic'):
            lines.append(loader % rep + work
                         + ' > /output/selected-%d.csv 2> /output/selected-%d.time' % (rep, rep))
        else:
            lines.append('%s > /output/selected-%d.csv 2> /output/selected-%d.time'
                         % (work, rep, rep))
        lines.append('echo $? > /output/selected-%d.rc' % rep)
        lines.append('wait $peer; echo $? > /output/peer-%d.rc' % rep)
    lines += ['/bin/busybox dmesg > /output/dmesg', 'exit 0']
    return chr(10).join(lines) + chr(10)


def collect_pair(text):
    found = PAIR.findall(text)
    if len(found) != 1:
        raise ValueError('expected one pair row, found %d' % len(found))
    row = dict(zip(('checks', 'value', 'tmpfs_ns', 'disk_ns', 'disk_short', 'disk_bytes'),
                   map(int, found[0])))
    return row


def collect(out, cycle, arm):
    rows = []
    stages = [('before', 'before', 'before'), ('after', 'after', 'after')]
    stages += [('peer-%d' % rep, 'peer', rep) for rep in range(REPS)]
    stages += [('selected-%d' % rep, 'selected', rep) for rep in range(REPS)]
    for name, stage, rep in stages:
        status = int(gzip.decompress(
            (out / 'guest' / ('%s.rc.gz' % name)).read_bytes()).strip())
        if status:
            raise RuntimeError('%s %s exit %d' % (out.name, name, status))
        text = gzip.decompress((out / 'guest' / ('%s.csv.gz' % name)).read_bytes()).decode()
        cell = collect_pair(text)
        resources = base.resources(gzip.decompress(
            (out / 'guest' / ('%s.time.gz' % name)).read_bytes()).decode())
        # The short-read count belongs to the disk loop only.
        for handle, elapsed, short in (('tmpfs', cell['tmpfs_ns'], 0),
                                       ('disk', cell['disk_ns'], cell['disk_short'])):
            row = dict(cycle=cycle, arm=arm, stage=stage, rep=rep, handle=handle,
                       checks=cell['checks'], value=cell['value'], elapsed_ns=elapsed,
                       short_reads=short, short_bytes=cell['disk_bytes'])
            row.update(resources)
            rows.append(row)
    return rows


def boot_one(tree, run, arm, name):
    from tools.kvm_guest import guest
    raw = tree / 'raw/specialization/perfile' / run
    out = raw / name
    out.mkdir(parents=True, exist_ok=True)
    image = peer.image_for(tree, arm)
    files = base.package_files(tree, arm) if arm in ('specialized', 'generic') else \
        {'low-level': tree / 'inputs/workloads/low-level'}
    disk = tree / 'inputs/workloads/e4/disk.raw'
    files['disk'] = disk
    script = launch(arm)
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    (out / 'launch.sh').write_text(script)
    guest(tree / 'raw/specialization/staging' / ('pf-' + name), out, image, files,
          script, 'guest', memory_mib=2048, kernel_args='pti=off', retire_staging=True,
          extra_qemu_args=('-drive', 'if=virtio,format=raw,readonly=on,cache=none,file='
                           + str(disk)))
    rows = collect(out, int(name.split('-')[0]), arm)
    if arm in ('specialized', 'generic'):
        records = base.publication(out)
        if len(records) != REPS or not all(
                r['attempted'] and r['published'] and r['restored_ok'] and r['returncode'] == 0
                for r in records):
            raise RuntimeError(name + ' publication: ' + json.dumps(records))
        (out / 'publication.json').write_text(json.dumps(records, indent=2) + chr(10))
    (out / 'rows.json').write_text(json.dumps(rows, indent=2) + chr(10))
    print(name + ' complete', flush=True)


def boot(tree, raw, out, arm):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.mkdir(exist_ok=True)
    argv = [str(peer.counter(tree, raw)), sys.executable, str(HERE / 'measure3.py'),
            '--tree', str(tree), '--run', out.parent.name,
            '--arm', arm, '--name', out.name, 'boot-one']
    with (out / 'boot.log').open('w') as log:
        log.write(json.dumps(argv) + chr(10))
        log.flush()
        subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True,
                       env=dict(os.environ, INSN_OUT=str(out / 'instructions.txt')))


def pairs(tree, run):
    raw = tree / 'raw/specialization/perfile' / run
    base.command(raw, 'assets', ['make', '-f', ROOT / 'runtime/measure/Makefile',
                                 'T=' + str(tree), 'all', 'e4-assets'])
    base.matched_stock(tree, raw)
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
    with (raw / 'perfile.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(rows=len(rows))), flush=True)


def summarize(tree, run):
    raw = tree / 'raw/specialization/perfile' / run
    rows = list(csv.DictReader((raw / 'perfile.csv').open()))
    for row in rows:
        row['elapsed_ns'] = float(row['elapsed_ns'])
    def per(arm, stage, handle):
        grouped = {}
        for row in rows:
            if (row['arm'], row['stage'], row['handle']) == (arm, stage, handle):
                grouped.setdefault(row['cycle'], []).append(row['elapsed_ns'])
        return {cycle: median(values) for cycle, values in grouped.items()}
    def short(arm, stage, handle):
        return sorted({int(row['short_reads']) for row in rows
                       if (row['arm'], row['stage'], row['handle']) == (arm, stage, handle)})
    table = []
    for arm in ARMS:
        for stage in ('before', 'peer', 'selected', 'after'):
            for handle in ('tmpfs', 'disk'):
                values = per(arm, stage, handle)
                if not values:
                    continue
                table.append(dict(arm=arm, stage=stage, handle=handle, n=len(values),
                                  median_ns=median(values.values()),
                                  min_ns=min(values.values()), max_ns=max(values.values()),
                                  short_reads=' '.join(map(str, short(arm, stage, handle)))))
    comparisons = [
        ('specialized', 'selected', 'specialized', 'peer'),
        ('specialized', 'peer', 'stock', 'peer'),
        ('specialized', 'selected', 'stock', 'selected'),
        ('generic', 'selected', 'generic', 'peer'),
    ]
    paired = []
    for left, left_stage, right, right_stage in comparisons:
        for handle in ('tmpfs', 'disk'):
            a, b = per(left, left_stage, handle), per(right, right_stage, handle)
            ratios = [a[c] / b[c] for c in sorted(a) if c in b and b[c]]
            if not ratios:
                continue
            paired.append(dict(left=left + '/' + left_stage, right=right + '/' + right_stage,
                               handle=handle, n=len(ratios), median_ratio=median(ratios),
                               min_ratio=min(ratios), max_ratio=max(ratios),
                               ratios=' '.join('%.4f' % v for v in ratios)))
    for name, table_rows in (('perfile-summary.csv', table), ('perfile-pairs.csv', paired)):
        if not table_rows:
            print(name + ': no rows', flush=True)
            continue
        with (raw / name).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table_rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(table_rows)
        print((raw / name).read_text(), flush=True)


def dry(tree, run):
    raw = tree / 'raw/specialization/perfile' / run
    facts = dict(run=str(raw), cycles=CYCLES, reps=REPS, arms={})
    for arm in ARMS:
        image = peer.image_for(tree, arm)
        script = launch(arm)
        subprocess.run(['bash', '-n'], input=script, text=True, check=True)
        facts['arms'][arm] = dict(image=str(image), present=image.is_file(),
                                   launch_lines=script.count(chr(10)))
        if arm == 'specialized':
            facts['arms'][arm]['package_present'] = all(
                Path(p).is_file() for p in base.package_files(tree, arm).values())
    disk = tree / 'inputs/workloads/e4/disk.raw'
    facts['disk'] = dict(path=str(disk), present=disk.is_file(),
                         bytes=disk.stat().st_size if disk.is_file() else 0)
    facts['payload'] = (tree / 'inputs/workloads/e4/filesystem/payload').is_file()
    facts['stock'] = Path(str(tree.parent / 'stock-isolation/inputs/stock.bzImage')).is_file()
    print(json.dumps(facts, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', default=time.strftime('perfile-%Y%m%d', time.gmtime()))
    parser.add_argument('--arm')
    parser.add_argument('--name')
    parser.add_argument('phase', choices=('dry', 'pairs', 'summarize', 'boot-one'))
    args = parser.parse_args()
    tree = args.tree.resolve()
    {'boot-one': lambda: boot_one(tree, args.run, args.arm, args.name),
     'pairs': lambda: pairs(tree, args.run),
     'summarize': lambda: summarize(tree, args.run),
     'dry': lambda: dry(tree, args.run)}[args.phase]()
