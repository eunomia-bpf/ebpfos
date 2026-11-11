"""E2 paired boots: the compiled private pread chain against matched stock.

The unchanged low-level file-read workload runs on a long-lived tmpfs
descriptor, so its calls reach shmem_file_operations exactly as the recorded
assumption states. One boot is one arm: the workload runs before publication
(Native bodies), then under the arm, then again after restoration. The stock
arm boots the matched unmodified kernel built from the same configuration with
no publication, so the paired specialized/stock ratio is what it is.

Every repetition keeps elapsed time, the workload's own nanosecond window,
user and system time, page faults, file-system I/O blocks and context switches.
Retired instructions come from the guest PMU; the isolation kernel prints
"unsupported CPU family ... software events only" for this host's model, so the
reported work counters are those that exist and the PMU fact is recorded per
boot rather than assumed.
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
CONFIG = json.loads((HERE / 'config.json').read_text())
CYCLES = int(CONFIG.get('paired_boots_planned', 5))
REPS = 3
STOCK_ARMS = ('stock', 'stock-o2', 'stock-features')
WORKLOAD = re.compile(r'^file-read,(\d+),(\d+),(\d+)$', re.M)
FIELDS = {
    'user_s': 'User time (seconds)',
    'system_s': 'System time (seconds)',
    'minor_faults': 'Minor (reclaiming a frame) page faults',
    'major_faults': 'Major (requiring I/O) page faults',
    'fs_in': 'File system inputs',
    'fs_out': 'File system outputs',
    'vol_ctx': 'Voluntary context switches',
    'invol_ctx': 'Involuntary context switches',
}
# What a specialization could remove: the security modules, audit, memory
# cgroups, seccomp, file notification and the CPU mitigations, each of which
# this configuration leaves off. The features arm boots with its mitigations on.
FEATURES = ('SECURITY', 'SECURITYFS', 'SECURITY_NETWORK', 'SECURITY_SELINUX', 'SECURITY_YAMA', 'AUDIT',
            'AUDITSYSCALL', 'MEMCG', 'SECCOMP', 'SECCOMP_FILTER', 'FSNOTIFY', 'INOTIFY_USER',
            'FANOTIFY', 'DNOTIFY', 'CPU_MITIGATIONS', 'HARDENED_USERCOPY', 'STACKPROTECTOR',
            'STACKPROTECTOR_STRONG')
FEATURE_ARGS = ''
METRICS = ('elapsed_ns', 'cpu_s', 'minor_faults', 'fs_in', 'instructions')


def command(raw, label, argv):
    raw.mkdir(parents=True, exist_ok=True)
    argv = list(map(str, argv))
    with (raw / (label + '.log')).open('w') as stream:
        stream.write(json.dumps(argv) + '\n')
        stream.flush()
        subprocess.run(argv, stdout=stream, stderr=subprocess.STDOUT, check=True)


def resources(text):
    """busybox time -v fields of one run; absent fields stay empty."""
    found = {}
    for line in text.splitlines():
        key, separator, value = line.partition(':')
        if separator:
            found[key.strip()] = value.strip()
    row = {}
    for name, key in FIELDS.items():
        match = re.search(r'-?\d+(?:\.\d+)?', found.get(key, ''))
        row[name] = float(match.group()) if match else ''
    return row


def workload(text):
    rows = [(int(checks), int(value), int(elapsed))
            for checks, value, elapsed in WORKLOAD.findall(text)]
    if len(rows) != 1:
        raise ValueError('expected one file-read row, found ' + str(len(rows)))
    return rows[0]


def launch(arm):
    """The guest's only command: unchanged workload, optional publication."""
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
    if arm in STOCK_ARMS:
        for rep in range(REPS):
            lines.append('/bin/busybox time -v /low-level file-read > /output/selected-%d.csv'
                         ' 2> /output/selected-%d.time' % (rep, rep))
            lines.append('echo $? > /output/selected-%d.rc' % rep)
    else:
        for rep in range(REPS):
            lines.append('/image-link --result /output/publication-%d.json --cgroup'
                         ' /sys/fs/cgroup/selected /candidate/image.tsv --'
                         ' /bin/busybox time -v /low-level file-read > /output/selected-%d.csv'
                         ' 2> /output/selected-%d.time' % (rep, rep, rep))
            lines.append('echo $? > /output/selected-%d.rc' % rep)
    for rep in range(REPS):
        lines.append('/bin/busybox time -v /low-level file-read > /output/after-%d.csv'
                     ' 2> /output/after-%d.time' % (rep, rep))
        lines.append('echo $? > /output/after-%d.rc' % rep)
    lines += ['/bin/busybox dmesg > /output/dmesg', 'exit 0']
    return '\n'.join(lines) + '\n'


def images(tree):
    """Kernel per arm; each stock image is a retained build of its own tree."""
    return {'stock': tree / 'inputs/stock-os.bzImage',
            'stock-o2': tree / 'inputs/stock-o2.bzImage',
            'stock-features': tree / 'inputs/stock-features.bzImage',
            'generic': tree / 'inputs/native.bzImage',
            'specialized': tree / 'inputs/native.bzImage'}


def retain(source, target, raw, label):
    """Keep a stock image in this tree's inputs without rebuilding it."""
    if not target.is_file():
        if not source.is_file():
            raise FileNotFoundError(str(source))
        shutil.copyfile(source, target)
        command(raw, label, ['true'])
    return target


def package_files(tree, arm):
    files = {'low-level': tree / 'inputs/workloads/low-level',
             'image-link': tree / 'toolchain/llvm-bpf/bin/image-link'}
    for path in (tree / 'inputs/usecases/specialization' / arm / 'package').iterdir():
        if path.is_file():
            files['candidate/' + path.name] = path.resolve()
    return files


def counter(tree, raw):
    """The host instruction counter, built once beside the tree's workloads."""
    from tools.aot.outputs import replace_if_changed
    target = tree / 'inputs/workloads/insn-count'
    raw.mkdir(parents=True, exist_ok=True)
    next_path = raw / 'insn-count.next'
    command(raw, 'insn-count-build',
            ['clang-18', '-O2', '-static', HERE / 'insn_count.c', '-o', next_path])
    replace_if_changed(next_path, target)
    target.chmod(0o755)
    return target


FREQ = '/sys/devices/system/cpu/cpu{}/cpufreq/scaling_cur_freq'


def host_frequencies():
    """Every core's current frequency in kHz, as the host exposes them."""
    reading = {}
    for path in Path('/sys/devices/system/cpu').glob('cpu[0-9]*/cpufreq'):
        core = int(path.parent.name[3:])
        try:
            reading[core] = int(Path(FREQ.format(core)).read_text().strip())
        except OSError:
            pass
    return reading


def write_frequencies(out, moment):
    """One sample of the host's clocking, written beside the boot.

    The guest sees a fixed reference clock and cannot observe the host's
    scaling governor, so a boot's speed is only visible outside the guest.
    """
    reading = host_frequencies()
    if not reading:
        return reading
    (out / ('host-%s.txt' % moment)).write_text(
        chr(10).join('%d %d' % (core, value) for core, value in sorted(reading.items()))
        + chr(10))
    return reading


def sampling(tree, raw, out, arm):
    """The boot, with the host's clocking sampled before and after it.

    The samples are taken here rather than in the boot's own child, so they
    bracket the whole guest rather than one stage of it.
    """
    before = write_frequencies(out, 'before')
    # SPECIAL_CPUSET restricts the whole guest to a fixed set of host CPUs, so a
    # caller can ask whether the host's fast and slow modes are a placement
    # effect. Unset means the guest runs wherever the scheduler puts it.
    cpuset = os.environ.get('SPECIAL_CPUSET', '').strip()
    pinned = ['taskset', '-c', cpuset] if cpuset else []
    (out / 'cpuset.txt').write_text((cpuset or 'unpinned') + chr(10))
    argv = [*pinned, str(counter(tree, raw)), sys.executable, str(HERE / 'measure.py'),
            '--tree', str(tree), '--run', out.parent.name,
            '--arm', arm, '--name', out.name, 'boot-one']
    with (out / 'boot.log').open('w') as log:
        log.write(json.dumps(argv) + chr(10))
        log.flush()
        subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True,
                       env=dict(os.environ, INSN_OUT=str(out / 'instructions.txt')))
    after = write_frequencies(out, 'after')
    if not (out / 'instructions.txt').is_file():
        raise RuntimeError('no instruction count for ' + out.name)
    seen = list(before.values()) + list(after.values())
    print(json.dumps(dict(boot=out.name, cores=len(before), min_khz=min(seen),
                          max_khz=max(seen))), flush=True)


def boot(tree, raw, out, arm, image, files):
    """One boot, counted from the host: the guests expose software events only."""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.mkdir(exist_ok=True)
    sampling(tree, raw, out, arm)


def boot_one(tree, run, arm, name):
    from tools.kvm_guest import guest
    raw = tree / 'raw/specialization/measure' / run
    out = raw / name
    out.mkdir(parents=True, exist_ok=True)
    image = images(tree)[arm]
    files = package_files(tree, arm) if arm not in STOCK_ARMS else \
        {'low-level': tree / 'inputs/workloads/low-level'}
    script = launch(arm)
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    (out / 'launch.sh').write_text(script)
    guest(tree / 'raw/specialization/staging' / name, out, image, files, script,
          'guest', memory_mib=2048, kernel_args=FEATURE_ARGS if arm == 'stock-features' else 'pti=off',
          retire_staging=True)
    rows = collect(out, int(name.split('-')[0]), arm)
    if arm not in STOCK_ARMS:
        records = publication(out)
        if len(records) != REPS:
            raise RuntimeError(name + ' kept ' + str(len(records))
                               + ' publication receipts of ' + str(REPS))
        for rep, record in enumerate(records):
            if not (record['attempted'] and record['published'] and record['restored_ok']
                    and record['returncode'] == 0):
                raise RuntimeError('%s publication %d: %s' % (name, rep, record))
        (out / 'publication.json').write_text(json.dumps(records, indent=2) + chr(10))
    (out / 'rows.json').write_text(json.dumps(rows, indent=2) + chr(10))
    print(name + ' complete', flush=True)


def status(out, stage, rep):
    """The workload's own exit status, read from the guest, not inferred."""
    path = out / 'guest' / ('%s-%d.rc.gz' % (stage, rep))
    return int(gzip.decompress(path.read_bytes()).strip())


def collect(out, cycle, arm):
    rows = []
    for stage in ('before', 'selected', 'after'):
        for rep in range(REPS):
            if status(out, stage, rep):
                raise RuntimeError('%s %s-%d exit %d' % (out.name, stage, rep,
                                                        status(out, stage, rep)))
            checks, value, elapsed = workload(gzip.decompress(
                (out / 'guest' / ('%s-%d.csv.gz' % (stage, rep))).read_bytes()).decode())
            row = dict(cycle=cycle, arm=arm, stage=stage, rep=rep, checks=checks,
                       value=value, elapsed_ns=elapsed)
            row.update(resources(gzip.decompress(
                (out / 'guest' / ('%s-%d.time.gz' % (stage, rep))).read_bytes()).decode()))
            rows.append(row)
    return rows


def publication(out):
    """The loader's own receipt for every published repetition of this boot."""
    records = []
    for rep in range(REPS):
        path = out / 'guest' / ('publication-%d.json.gz' % rep)
        if not path.is_file():
            continue
        record = json.loads(gzip.decompress(path.read_bytes()))
        # Each copy carries its load record; publication is a field of that
        # record, null before the owning publication call.
        load = record['functions'][0]['copies'][0]['load']
        outcome = load.get('publication') or {}
        records.append(dict(linked=record['linked_entries'],
                            restored=record['restored_entries'],
                            attempted=record['publication_attempted'],
                            tier=load.get('tier', ''),
                            published=outcome.get('published', False),
                            restored_ok=outcome.get('restored', False),
                            program_id=load.get('program_id', 0),
                            returncode=record['returncode'],
                            verified_error=load.get('verified_error', 0)))
    return records


def matched_stock(tree, raw):
    return retain(tree.parent / 'stock-isolation/inputs/stock.bzImage',
                  tree / 'inputs/stock-os.bzImage', raw, 'retain-stock')


def counters(raw):
    """Which hardware counters exist here, recorded rather than assumed."""
    facts = {}
    for name, path in (('kvm/enable_pmu', '/sys/module/kvm/parameters/enable_pmu'),
                       ('kvm_intel/enable_pmu', '/sys/module/kvm_intel/parameters/enable_pmu')):
        try:
            facts[name] = Path(path).read_text().strip()
        except OSError:
            facts[name] = 'absent'
    facts['perf'] = shutil.which('perf') or 'absent'
    raw.mkdir(parents=True, exist_ok=True)
    (raw / 'counters.json').write_text(json.dumps(facts, indent=2) + chr(10))
    print(json.dumps(facts), flush=True)


def measure(tree, run, arms):
    raw = tree / 'raw/specialization/measure' / run
    counters(raw)
    command(raw, 'assets', ['make', '-f', ROOT / 'runtime/measure/Makefile', 'T=' + str(tree), 'all'])
    known, stock = images(tree), matched_stock(tree, raw)
    known['stock'] = stock
    for cycle in range(CYCLES):
        for index in range(len(arms)):
            arm = arms[(cycle + index) % len(arms)]
            if not known[arm].is_file():
                raise FileNotFoundError(str(known[arm]))
            out = raw / ('%02d-%s' % (cycle, arm))
            if (out / 'rows.json').is_file() and (out / 'instructions.txt').is_file():
                print('%s reused' % out.name, flush=True)
                continue
            boot(tree, raw, out, arm, known[arm], None)
            print('%s complete' % out.name, flush=True)
    rows, absent = [], []
    for out in sorted(raw.glob('[0-9][0-9]-*')):
        if not (out / 'rows.json').is_file():
            absent.append(out.name)
            continue
        counted = (out / 'instructions.txt').read_text().strip()
        for row in json.loads((out / 'rows.json').read_text()):
            row['instructions'] = int(counted) if counted.lstrip('-').isdigit() else ''
            rows.append(row)
    if absent:
        print('incomplete boots: ' + ' '.join(absent), flush=True)
    write(raw, rows, '-o2' if arms[0] == 'stock-o2' else '-features' if arms[1] == 'stock-features' else '')
    return rows


def build_o2(tree, raw):
    """Unmodified upstream stock with the upstream default -O2, same config."""
    from tools.aot.build import stock as build_stock
    revision = (tree.parent / 'stock-isolation/source.commit').read_text().strip()
    config = raw / 'kernel-o2.config'
    lines = []
    for line in tree.joinpath('kernel.config').read_text().splitlines():
        if line.startswith('CONFIG_CC_OPTIMIZE_FOR_PERFORMANCE'):
            lines.append('CONFIG_CC_OPTIMIZE_FOR_PERFORMANCE=y')
        elif line.startswith('CONFIG_CC_OPTIMIZE_FOR_SIZE'):
            lines.append('# CONFIG_CC_OPTIMIZE_FOR_SIZE is not set')
        else:
            lines.append(line)
    raw.mkdir(parents=True, exist_ok=True)
    config.write_text('\n'.join(lines) + '\n')
    image = build_stock(ROOT / 'kernel', tree.parent / 'stock-o2', config, revision,
                        raw / 'stock-o2', seed=tree / 'build', pahole=tree / 'pahole')
    return retain(image, tree / 'inputs/stock-o2.bzImage', raw, 'retain-stock-o2')


def build_features(tree, raw):
    """Upstream stock with this configuration plus the features a specialization could remove."""
    from tools.aot.build import stock as build_stock
    revision = (tree.parent / 'stock-isolation/source.commit').read_text().strip()
    config = raw / 'kernel-features.config'
    lines = [line for line in tree.joinpath('kernel.config').read_text().splitlines()
             if not any(line in ('CONFIG_%s=y' % name, '# CONFIG_%s is not set' % name) for name in FEATURES)]
    lines += ['CONFIG_%s=y' % name for name in FEATURES]
    raw.mkdir(parents=True, exist_ok=True)
    config.write_text('\n'.join(lines) + '\n')
    image = build_stock(ROOT / 'kernel', tree.parent / 'stock-features', config, revision,
                        raw / 'stock-features', seed=tree / 'build', pahole=tree / 'pahole')
    return retain(image, tree / 'inputs/stock-features.bzImage', raw, 'retain-stock-features')


def write(raw, rows, suffix=''):
    if not rows:
        return
    with (raw / ('measure%s.csv' % suffix)).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(rows=len(rows), file=str(raw / ('measure%s.csv' % suffix)))), flush=True)


def summarize(tree, run):
    raw = tree / 'raw/specialization/measure' / run
    rows = []
    for path in sorted(raw.glob('measure*.csv')):
        rows += list(csv.DictReader(path.open()))
    if not rows:
        raise SystemExit('no measurements under ' + str(raw))
    for row in rows:
        row['cpu_s'] = float(row['user_s']) + float(row['system_s'])
        for name in ('elapsed_ns', 'minor_faults', 'fs_in'):
            row[name] = float(row[name])
        row['instructions'] = float(row['instructions']) if row['instructions'] != '' else ''
    summary = []
    for arm in sorted({row['arm'] for row in rows}):
        for stage in ('before', 'selected', 'after'):
            for metric in METRICS:
                group = [row[metric] for row in rows if row['arm'] == arm and row['stage'] == stage
                         and row[metric] != '']
                if not group:
                    continue
                summary.append(dict(arm=arm, stage=stage, metric=metric, n=len(group),
                                    median=median(group), minimum=min(group), maximum=max(group)))
    def per_cycle(arm, stage, metric):
        return {row['cycle']: median([other[metric] for other in rows
                if other['arm'] == arm and other['stage'] == stage and other['cycle'] == row['cycle']
                and other[metric] != '']) for row in rows if row['arm'] == arm and row['stage'] == stage}
    pairs = []
    comparisons = [('specialized', 'selected', 'stock', 'selected'),
                   ('generic', 'selected', 'stock', 'selected'),
                   ('specialized', 'selected', 'generic', 'selected'),
                   ('specialized', 'selected', 'specialized', 'before'),
                   ('specialized', 'after', 'specialized', 'before'),
                   ('specialized', 'selected', 'stock-o2', 'selected')]
    for numerator, up_stage, denominator, down_stage in comparisons:
        for metric in METRICS:
            top = per_cycle(numerator, up_stage, metric)
            bottom = per_cycle(denominator, down_stage, metric)
            ratios = [top[cycle] / bottom[cycle] for cycle in sorted(top)
                      if cycle in bottom and bottom[cycle]]
            if not ratios:
                continue
            pairs.append(dict(numerator=numerator + '/' + up_stage,
                              denominator=denominator + '/' + down_stage, metric=metric,
                              n=len(ratios), median_ratio=median(ratios),
                              min_ratio=min(ratios), max_ratio=max(ratios),
                              below_one=sum(value < 1 for value in ratios),
                              ratios=' '.join('%.4f' % value for value in ratios)))
    for name, table in (('measure-summary.csv', summary), ('measure-pairs.csv', pairs)):
        with (raw / name).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(table)
        print((raw / name).read_text(), flush=True)


def dry(tree, run):
    """Seconds-long check of what the queued job will execute."""
    raw = tree / 'raw/specialization/measure' / run
    facts = dict(run=str(raw), cycles=CYCLES, reps=REPS, arms={})
    for arm, image in images(tree).items():
        entry = dict(image=str(image), present=image.is_file())
        if arm in ('generic', 'specialized'):
            package = tree / 'inputs/usecases/specialization' / arm / 'package'
            entry['package'] = str(package)
            entry['files'] = {name: str(path) for name, path in package_files(tree, arm).items()}
            entry['present'] = all(Path(path).is_file() for path in entry['files'].values())
        script = launch(arm)
        subprocess.run(['bash', '-n'], input=script, text=True, check=True)
        entry['launch_lines'] = script.count('\n')
        facts['arms'][arm] = entry
    facts['modules'] = ['tools.kvm_guest', 'tools.aot.build', 'tools.aot.outputs',
                        'runtime.link.source_proposal', 'runtime.link.image',
                        'tools.aot.prepare', 'tools.aot.export']
    for name in facts['modules']:
        __import__(name)
    import ast
    ast.parse((HERE / 'measure.py').read_text())
    facts['binaries'] = {name: str(path) for name, path in (
        ('qemu', shutil.which('qemu-system-x86_64')), ('cpio', shutil.which('cpio')),
        ('clang', shutil.which('clang-18')), ('opt', shutil.which('opt-18')))}

    facts['stock_source'] = str(tree.parent / 'stock-isolation/inputs/stock.bzImage')
    facts['stock_present'] = Path(facts['stock_source']).is_file()
    facts['kernel_config'] = str(tree / 'kernel.config')
    facts['config_optimize'] = [line for line in (tree / 'kernel.config').read_text().splitlines()
                                if line.startswith('CONFIG_CC_OPTIMIZE') or line.startswith('CONFIG_LTO_CLANG')]
    print(json.dumps(facts, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', default=time.strftime('measure-%Y%m%d', time.gmtime()))
    parser.add_argument('phase', choices=('dry', 'pairs', 'o2', 'features', 'summarize', 'boot-one'))
    parser.add_argument('--arm')
    parser.add_argument('--name')
    args = parser.parse_args()
    tree = args.tree.resolve()
    if args.phase == 'boot-one':
        boot_one(tree, args.run, args.arm, args.name)
    elif args.phase == 'dry':
        dry(tree, args.run)
    elif args.phase == 'pairs':
        measure(tree, args.run, ('stock', 'generic', 'specialized'))
    elif args.phase == 'o2':
        raw = tree / 'raw/specialization/measure' / args.run
        image = tree / 'inputs/stock-o2.bzImage'
        if not image.is_file():
            build_o2(tree, raw)
        measure(tree, args.run, ('stock-o2', 'specialized'))
    elif args.phase == 'features':
        raw = tree / 'raw/specialization/measure' / args.run
        if not (tree / 'inputs/stock-features.bzImage').is_file():
            build_features(tree, raw)
        measure(tree, args.run, ('stock', 'stock-features'))
    else:
        summarize(tree, args.run)
