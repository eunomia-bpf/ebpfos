"""E5's two scopes with an unchanged peer: one process, one open file.

The operator's use case is a kernel function per file and process combination.
This measures the two selections this image already implements, with a peer
that keeps the original path:

  process   one workload process joins the selected cgroup and runs under the
            published rule; a peer process runs the same unchanged workload
            outside the cgroup, concurrently, and pays for its own path only.
  file      the choice is cached per open handle, separately from the shared
            inode, so the selected process's handle and the peer's handle are
            two files on the same tmpfs: one specialized, one original.

Each boot therefore runs: a peer baseline before publication, the concurrent
pair (peer outside while the selected child is published under a cgroup), and a
peer baseline after restoration. A boot of the unmodified image with no loader
gives the same three cells without any selection, which is what separates
selection cost from image cost.

usage: measure2.py --tree TREE --run NAME [dry|pairs|summarize]
"""
import argparse
import csv
import gzip
import json
import os
import re
import shutil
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

CYCLES = 3
REPS = 2
# 'generic' is the compiled image with the private chain that has no
# constant-field substitution: the peer control for the transform itself.
ARMS = ('stock', 'generic', 'specialized')


def image_for(tree, arm):
    if arm == 'generic':
        return tree / 'inputs/native.bzImage'
    return base.images(tree)[arm]


def launch(arm):
    """Peer outside the cgroup, selected child inside it, both byte-checked."""
    lines = ['exec 2>/output/controller.stderr', 'set -e',
             '/bin/busybox ln -s busybox /bin/sh',
             '/bin/busybox mkdir -p /tmp /sys/fs/cgroup',
             '/bin/busybox mount -t tmpfs none /tmp',
             '/bin/busybox mount -t cgroup2 none /sys/fs/cgroup',
             '/bin/busybox mkdir /sys/fs/cgroup/selected', 'set +e']
    for rep in range(REPS):
        lines.append('/bin/busybox time -v /low-level file-read > /output/before-%d.csv'
                     ' 2> /output/before-%d.time' % (rep, rep))
        lines.append('echo $? > /output/before-%d.rc' % rep)
    if arm in ('specialized', 'generic'):
        for rep in range(REPS):
            # The peer starts first and stays outside the cgroup throughout.
            lines.append('/bin/busybox time -v /low-level file-read > /output/peer-%d.csv'
                         ' 2> /output/peer-%d.time &' % (rep, rep))
            lines.append('peer=$!')
            # --result is only read at the first position, then --jit-metadata.
            lines.append('/image-link --result /output/publication-%d.json --jit-metadata'
                         ' --cgroup /sys/fs/cgroup/selected /candidate/image.tsv --'
                         ' /bin/busybox time -v /low-level file-read > /output/selected-%d.csv'
                         ' 2> /output/selected-%d.time' % (rep, rep, rep))
            lines.append('echo $? > /output/selected-%d.rc' % rep)
            lines.append('wait $peer; echo $? > /output/peer-%d.rc' % rep)
    else:
        for rep in range(REPS):
            lines.append('/bin/busybox time -v /low-level file-read > /output/peer-%d.csv'
                         ' 2> /output/peer-%d.time &' % (rep, rep))
            lines.append('peer=$!')
            lines.append('/bin/busybox time -v /low-level file-read > /output/selected-%d.csv'
                         ' 2> /output/selected-%d.time' % (rep, rep))
            lines.append('echo $? > /output/selected-%d.rc' % rep)
            lines.append('wait $peer; echo $? > /output/peer-%d.rc' % rep)
    for rep in range(REPS):
        lines.append('/bin/busybox time -v /low-level file-read > /output/after-%d.csv'
                     ' 2> /output/after-%d.time' % (rep, rep))
        lines.append('echo $? > /output/after-%d.rc' % rep)
    lines += ['/bin/busybox dmesg > /output/dmesg', 'exit 0']
    return chr(10).join(lines) + chr(10)


def boot_one(tree, run, arm, name):
    from tools.kvm_guest import guest
    raw = tree / 'raw/specialization/selection' / run
    out = raw / name
    out.mkdir(parents=True, exist_ok=True)
    image = image_for(tree, arm)
    files = base.package_files(tree, arm) if arm in ('specialized', 'generic') else \
        {'low-level': tree / 'inputs/workloads/low-level'}
    script = launch(arm)
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    (out / 'launch.sh').write_text(script)
    guest(tree / 'raw/specialization/staging' / ('sel-' + name), out, image, files,
          script, 'guest', memory_mib=2048, kernel_args='pti=off', retire_staging=True)
    rows = collect(out, int(name.split('-')[0]), arm)
    records = []
    if arm in ('specialized', 'generic'):
        records = base.publication(out)
        if len(records) != REPS or not all(
                r['attempted'] and r['published'] and r['restored_ok'] and r['returncode'] == 0
                for r in records):
            raise RuntimeError(name + ' publication: ' + json.dumps(records))
        (out / 'publication.json').write_text(json.dumps(records, indent=2) + chr(10))
        (out / 'control.csv').write_text(control(out))
    (out / 'rows.json').write_text(json.dumps(rows, indent=2) + chr(10))
    print(name + ' complete', flush=True)


def control(out):
    """The loader's own cold-path timings, from the same stream as the workload.

    The loader prints loading/loaded/linked/control_ns lines on its stdout and
    the workload prints its one CSV row there too, so one file holds both.
    """
    lines = []
    for rep in range(REPS):
        text = gzip.decompress((out / 'guest' / ('selected-%d.csv.gz' % rep)).read_bytes()).decode()
        for name, value in re.findall(r'^control_ns\t(\w+)\t(-?\d+)$', text, re.M):
            lines.append('%s,%s,%s\n' % (rep, name, value))
    return ''.join(lines)


def collect(out, cycle, arm):
    rows = []
    for stage in ('before', 'peer', 'selected', 'after'):
        for rep in range(REPS):
            path = out / 'guest' / ('%s-%d.rc.gz' % (stage, rep))
            status = int(gzip.decompress(path.read_bytes()).strip())
            if status:
                raise RuntimeError('%s %s-%d exit %d' % (out.name, stage, rep, status))
            checks, value, elapsed = base.workload(gzip.decompress(
                (out / 'guest' / ('%s-%d.csv.gz' % (stage, rep))).read_bytes()).decode())
            row = dict(cycle=cycle, arm=arm, stage=stage, rep=rep, checks=checks,
                       value=value, elapsed_ns=elapsed)
            row.update(base.resources(gzip.decompress(
                (out / 'guest' / ('%s-%d.time.gz' % (stage, rep))).read_bytes()).decode()))
            rows.append(row)
    return rows


def counters(raw):
    facts = {}
    for name, path in (('kvm/enable_pmu', '/sys/module/kvm/parameters/enable_pmu'),):
        try:
            facts[name] = Path(path).read_text().strip()
        except OSError:
            facts[name] = 'absent'
    raw.mkdir(parents=True, exist_ok=True)
    (raw / 'counters.json').write_text(json.dumps(facts, indent=2) + chr(10))
    print(json.dumps(facts), flush=True)


def counter(tree, raw):
    from tools.aot.outputs import replace_if_changed
    target = tree / 'inputs/workloads/insn-count'
    if target.is_file():
        return target
    raw.mkdir(parents=True, exist_ok=True)
    nxt = raw / 'insn-count.next'
    base.command(raw, 'insn-count-build', ['clang-18', '-O2', '-static',
                                           HERE / 'insn_count.c', '-o', nxt])
    replace_if_changed(nxt, target)
    target.chmod(0o755)
    return target


def boot(tree, raw, out, arm):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.mkdir(exist_ok=True)
    argv = [str(counter(tree, raw)), sys.executable, str(HERE / 'measure2.py'),
            '--tree', str(tree), '--run', out.parent.name,
            '--arm', arm, '--name', out.name, 'boot-one']
    with (out / 'boot.log').open('w') as log:
        log.write(json.dumps(argv) + chr(10))
        log.flush()
        subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True,
                       env=dict(os.environ, INSN_OUT=str(out / 'instructions.txt')))


def pairs(tree, run):
    raw = tree / 'raw/specialization/selection' / run
    counters(raw)
    base.command(raw, 'assets', ['make', '-f', ROOT / 'runtime/measure/Makefile',
                                 'T=' + str(tree), 'all'])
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
    write(raw, rows)
    return rows


def write(raw, rows):
    if not rows:
        return
    with (raw / 'selection.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(rows=len(rows))), flush=True)


METRICS = ('elapsed_ns', 'minor_faults')


def summarize(tree, run):
    raw = tree / 'raw/specialization/selection' / run
    rows = list(csv.DictReader((raw / 'selection.csv').open()))
    for row in rows:
        row['cpu_s'] = float(row['user_s']) + float(row['system_s'])
        for name in ('elapsed_ns', 'minor_faults'):
            row[name] = float(row[name])
        row['instructions'] = float(row['instructions']) if row['instructions'] != '' else ''
    metrics = METRICS + ('cpu_s',)
    def per(arm, stage, metric):
        grouped = {}
        for row in rows:
            if row['arm'] == arm and row['stage'] == stage and row[metric] != '':
                grouped.setdefault(row['cycle'], []).append(row[metric])
        return {cycle: median(values) for cycle, values in grouped.items()}
    table = []
    for arm in ARMS:
        for stage in ('before', 'peer', 'selected', 'after'):
            for metric in metrics:
                values = per(arm, stage, metric)
                if not values:
                    continue
                table.append(dict(arm=arm, stage=stage, metric=metric, n=len(values),
                                  median=median(values.values()),
                                  minimum=min(values.values()),
                                  maximum=max(values.values())))
    comparisons = [
        # Across images, same stage: the selected handle against stock's.
        ('specialized', 'selected', 'stock', 'selected'),
        # The peer pays no selection in either image: image cost only.
        ('specialized', 'peer', 'stock', 'peer'),
        ('specialized', 'peer', 'generic', 'peer'),
        # Within one boot: the selected process against its own peer.
        ('specialized', 'selected', 'specialized', 'peer'),
        ('generic', 'selected', 'generic', 'peer'),
        # Selection itself, from the same image with and without publication.
        ('specialized', 'selected', 'specialized', 'before'),
    ]
    paired = []
    for left, left_stage, right, right_stage in comparisons:
        for metric in metrics:
            a, b = per(left, left_stage, metric), per(right, right_stage, metric)
            ratios = [a[c] / b[c] for c in sorted(a) if c in b and b[c]]
            if not ratios:
                continue
            paired.append(dict(left=left + '/' + left_stage, right=right + '/' + right_stage,
                               metric=metric, n=len(ratios), median_ratio=median(ratios),
                               min_ratio=min(ratios), max_ratio=max(ratios),
                               ratios=' '.join('%.4f' % value for value in ratios)))
    for name, table_rows in (('selection-summary.csv', table), ('selection-pairs.csv', paired)):
        if not table_rows:
            print(name + ': no rows', flush=True)
            continue
        with (raw / name).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table_rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(table_rows)
        print(name + ':', len(table_rows), 'rows', flush=True)


def dry(tree, run):
    raw = tree / 'raw/specialization/selection' / run
    facts = dict(run=str(raw), cycles=CYCLES, reps=REPS, arms={})
    for arm in ARMS:
        image = image_for(tree, arm)
        entry = dict(image=str(image), present=image.is_file())
        if arm == 'specialized':
            files = base.package_files(tree, arm)
            entry['files_present'] = all(Path(path).is_file() for path in files.values())
        script = launch(arm)
        subprocess.run(['bash', '-n'], input=script, text=True, check=True)
        entry['launch_lines'] = script.count(chr(10))
        facts['arms'][arm] = entry
    for name in ('tools.kvm_guest', 'tools.aot.outputs'):
        __import__(name)
    facts['stock_source'] = str(tree.parent / 'stock-isolation/inputs/stock.bzImage')
    facts['stock_present'] = Path(facts['stock_source']).is_file()
    print(json.dumps(facts, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', default=time.strftime('selection-%Y%m%d', time.gmtime()))
    parser.add_argument('--arm')
    parser.add_argument('--name')
    parser.add_argument('phase', choices=('dry', 'pairs', 'summarize', 'boot-one'))
    args = parser.parse_args()
    tree = args.tree.resolve()
    if args.phase == 'boot-one':
        boot_one(tree, args.run, args.arm, args.name)
    elif args.phase == 'pairs':
        pairs(tree, args.run)
    elif args.phase == 'summarize':
        summarize(tree, args.run)
    else:
        dry(tree, args.run)
