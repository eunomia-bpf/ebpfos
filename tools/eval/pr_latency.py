"""Time the diagnostic pair in one guest or compare retained runs."""
import argparse
import csv
import gzip
import io
import json
from itertools import groupby
from math import isfinite
import os
from pathlib import Path
from statistics import median
import subprocess
import tempfile

from runtime.link.component_version import build_library
from tools import toolchain
from tools.eval.workloads.applications import runtime_dependencies
from tools.kvm_guest import guest

ROOT = Path(__file__).resolve().parents[2]
WARMUP = 2
ROUNDS = 10
CALLS = 200_000
SINGLE = 'Recorded run'
METRICS = {
    'ordinary': 'Ordinary getpid before publication (ns/call)',
    'active': 'Ordinary getpid with unrelated pair active (ns/call)',
    'safe': 'Safe component load and verification (ns)',
    'livepatch': 'Livepatch component load and verification (ns)',
    'publish': 'Safe two-entry publication (ns)',
    'rollback': 'Safe two-entry rollback (ns)',
}


def prepare(work):
    lib = build_library(work)
    archive = toolchain.path('libbpf')
    includes = ['-I'+str(archive.parent.parent/'uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
                '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I/usr/include/x86_64-linux-gnu']
    driver = work/'bench'
    subprocess.run(['cc', '-O2', '-Wall', '-Wextra', *includes, '-I'+str(ROOT/'runtime/link'),
                    Path(__file__).with_suffix('.c'), '-L'+str(lib.parent), '-lcomponent',
                    '-o', driver], check=True)
    files = {'bench': driver, 'libcomponent.so': lib}
    files.update(runtime_dependencies(files, [(lib.parent, '')]))
    pair = work/'pair.o'
    subprocess.run(['clang-18', '-O2', '-g', '-target', 'bpf', '-I'+str(archive.parent), *includes,
                    '-c', ROOT/'runtime/tests/component_cgroup_versions.bpf.c',
                    '-o', pair], check=True)
    files['pair.o'] = pair
    return files


def summarize(raw, *, rounds=ROUNDS, warmup=WARMUP):
    reader = csv.DictReader(io.StringIO(raw))
    if reader.fieldnames != ['round', *METRICS]:
        raise ValueError('unexpected timing columns')
    rows = list(reader)
    if any(None in r or None in r.values() for r in rows):
        raise ValueError('incomplete or extra timing columns')
    if rounds <= 0 or warmup < 0:
        raise ValueError('invalid measurement or warmup count')
    if [int(r['round']) for r in rows] != list(range(rounds + warmup)):
        raise ValueError('missing or out-of-order rounds')
    samples = {k: [float(r[k]) for r in rows] for k in METRICS}
    if any(not isfinite(x) or x <= 0 for values in samples.values() for x in values):
        raise ValueError('expected finite positive timings')
    return {k: median(values[warmup:]) for k, values in samples.items()}


def table(current, baseline, labels=None):
    if baseline is None:
        lines = [f'| Benchmark / metric | {SINGLE} |', '| --- | --- |']
        lines.extend(f'| {title} | {current[key]:.2f} |' for key, title in METRICS.items())
        return '\n'.join(lines)+'\n'

    left, right = labels or ('`main`', 'this PR')
    lines = [f'| Benchmark / metric | {left} | {right} | change |', '| --- | --- | --- | --- |']
    for key, title in METRICS.items():
        value = current[key]
        old = baseline[key]
        lines.append(f'| {title} | {old:.2f} | {value:.2f} | {(value/old-1):+.2%} |')
    return '\n'.join(lines)+'\n'


def read_run(out):
    """Derive the report from the recorded settings and the guest export."""
    run = json.loads((out/'run.json').read_text())
    config = run['config']

    def read(name):
        return gzip.decompress((out/'latency'/(name+'.gz')).read_bytes()).decode()

    if int(read('launch.rc')):
        raise RuntimeError(read('bench.log')[-2000:])
    cpu = next((line.partition(':')[2].strip() for line in read('cpuinfo').splitlines()
                if line.startswith('model name')), None)
    if not cpu:
        raise ValueError(f'missing guest CPU in {out}')
    placement = out/'latency-placement.json.gz'
    if placement.is_file():
        samples = json.loads(gzip.decompress(placement.read_bytes()))
        run['vcpu0_host_cpus'] = [s['host_cpu'] for s in samples if s['vcpu'] == 0]
    config['cpu'] = cpu
    run.update(kernel=read('version').strip(),
               medians=summarize(read('times.csv'), rounds=config['rounds'], warmup=config['warmup']))
    return run


def check_config(config, baseline):
    if baseline is None:
        return
    expected = baseline['config'].copy()
    # Only the guest export tells us which CPU the guest saw.
    if 'cpu' not in config:
        expected.pop('cpu', None)
    differences = expected.keys() ^ config.keys()
    differences.update(k for k in expected.keys() & config.keys() if expected[k] != config[k])
    if differences:
        raise ValueError('guest configuration differs for ' + ', '.join(sorted(differences)))


def cpu_ranges(cpus):
    """Format the sorted launch affinity as a compact CPU list."""
    ranges = []
    for _, group in groupby(enumerate(cpus), key=lambda item: item[1] - item[0]):
        first, *rest = (cpu for _, cpu in group)
        ranges.append(f'{first}-{rest[-1]}' if rest else str(first))
    return ','.join(ranges)


def comparison(run, baseline, labels=None):
    config = run['config']
    check_config(config, baseline)
    report = table(run['medians'], baseline['medians'] if baseline else None, labels)
    # Replay uses the recorded settings, including runs made with older defaults.
    settings = [('cpu', '{}'), ('cpus', '{} vCPUs'), ('memory_mib', '{} MiB'),
                ('scope', '{} scope'), ('warmup', 'warmup rounds = {}'),
                ('rounds', 'measured rounds = {}'), ('calls', '{} calls per getpid sample')]
    details = [fmt.format(config[key]) for key, fmt in settings if key in config]
    report += '\nGuest and sampling — ' + ', '.join(details) + '.\n'
    left, right = labels or ('main', 'this PR')
    columns = [(left, baseline), (right, run)] if baseline else [(SINGLE, run)]
    if any(record.get('revision') or record.get('input_revisions') for _, record in columns):
        report += '\nReported revisions\n\n'
        for column, record in columns:
            inputs = record.get('input_revisions', {})
            kernel = inputs.get('kernel', 'unrecorded')
            library = inputs.get('library', 'unrecorded')
            source = record.get('revision', 'unrecorded')
            report += (f'- {column} uses kernel `{kernel}` and component library `{library}`'
                       f' with benchmark source `{source}`\n')
    for column, record in columns:
        if 'host_cpu_affinity' in record:
            allowed = cpu_ranges(record['host_cpu_affinity'])
            report += f'\n{column} host CPUs allowed at launch — {allowed}.\n'
        if 'vcpu0_host_cpus' in record:
            cpus = record['vcpu0_host_cpus']
            observed = ', '.join(map(str, sorted(set(cpus)))) or 'unavailable'
            report += f'\n{column} host CPUs observed for vCPU 0 over the boot ({len(cpus)} samples) — {observed}.\n'
    return report


def reports(runs, baselines, labels):
    """Keep the original table for one run and number each repeated comparison."""
    if len(runs) == len(baselines) == 1:
        return comparison(runs[0], baselines[0], labels)
    if len(runs) == 1:
        runs = runs * len(baselines)
    elif len(baselines) == 1:
        baselines = baselines * len(runs)
    heading = 'Run' if baselines[0] is None else 'Comparison'
    pairs = zip(runs, baselines, strict=True)
    return '\n'.join(f'### {heading} {i}\n\n{comparison(run, base, labels)}'
                     for i, (run, base) in enumerate(pairs, 1))


def paired_summary(runs, baselines, labels=None):
    """Give each pair of boot medians equal weight."""
    for side in (runs, baselines):
        for record in side[1:]:
            check_config(record['config'], side[0])
            for key in ('revision', 'kernel', 'input_revisions'):
                if record.get(key) != side[0].get(key):
                    raise ValueError(f'paired summary needs consistent {key} within each group')

    lines = [f'### Paired changes ({len(runs)} pairs)', '',
             '| Benchmark / metric | Median | Minimum | Maximum |',
             '| --- | --- | --- | --- |']

    def summarize_changes(title, changes):
        lines.append(f'| {title} | {median(changes):+.2%} | {min(changes):+.2%} | {max(changes):+.2%} |')

    pairs = list(zip(baselines, runs, strict=True))
    for key, title in METRICS.items():
        summarize_changes(title, [run['medians'][key] / base['medians'][key] - 1
                                  for base, run in pairs])

    def ratio(record):
        medians = record['medians']
        return medians['active'] / medians['ordinary']

    def last_cpu(record):
        samples = record.get('vcpu0_host_cpus')
        last = samples[-1] if samples else 'unavailable'
        if 'host_cpu_affinity' in record:
            return f"{last} (allowed {cpu_ranges(record['host_cpu_affinity'])})"
        return last

    def timings(record):
        values = record['medians']
        return f"{values['active']:.2f} / {values['ordinary']:.2f} = {ratio(record):.5f}"

    changes = [ratio(run) / ratio(base) - 1 for base, run in pairs]
    summarize_changes('Active / ordinary getpid ratio', changes)
    left, right = labels or ('main', 'this PR')
    lines.extend(['', 'Last host CPU sampled for vCPU 0 during each boot. '
                  'Parentheses show the launcher affinity when recorded. '
                  'These samples cannot locate individual rounds. '
                  'Getpid medians are in ns/call.', '',
                  f'| Pair | {left} CPU | {right} CPU | {left} active / ordinary | '
                  f'{right} active / ordinary | Ratio change |',
                  '| --- | --- | --- | --- | --- | --- |'])
    for i, ((base, run), change) in enumerate(zip(pairs, changes), 1):
        lines.append(f'| {i} | {last_cpu(base)} | {last_cpu(run)} | '
                     f'{timings(base)} | {timings(run)} | {change:+.2%} |')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--image', type=Path)
    source.add_argument('--replay', type=Path, action='append',
                        help='report a saved run without booting, repeat for more runs')
    parser.add_argument('--output', type=Path, help='fresh directory for an image run')
    parser.add_argument('--baseline', type=Path, action='append',
                        help='previous run directory, repeat to compare in order')
    parser.add_argument('--labels', nargs=2, metavar=('BEFORE', 'AFTER'),
                        help='override the two comparison headings for this report')
    parser.add_argument('--paired-summary', action='store_true',
                        help='append the median and range of changes across distinct replay pairs')
    parser.add_argument('--prepare-only', action='store_true')
    parser.add_argument('--kernel-revision', help='source revision used to build the image')
    parser.add_argument('--library-revision', help='source revision used to build libcomponent.so')
    args = parser.parse_args()
    revisions = {name: rev for name, rev in [('kernel', args.kernel_revision),
                                             ('library', args.library_revision)] if rev}
    if args.replay and (args.output or args.prepare_only or revisions):
        parser.error('output, preparation and build revisions require --image')
    if args.image and not args.output:
        parser.error('--image requires --output')
    if args.labels:
        if not args.baseline:
            parser.error('--labels requires --baseline')
        args.labels = [label.strip() for label in args.labels]
        if any('|' in label or len(label.splitlines()) != 1 for label in args.labels):
            parser.error('use nonempty single-line headings without pipes')
    if args.paired_summary:
        if not args.replay or len(args.replay) < 2 or len(args.baseline or []) != len(args.replay):
            parser.error('--paired-summary requires at least two matching --baseline and --replay pairs')
        seen = set()
        exports = set()
        for path in args.baseline + args.replay:
            sample = (path/'latency/times.csv.gz').stat()
            key = sample.st_dev, sample.st_ino
            if key in seen:
                parser.error(f'--paired-summary requires distinct timing files, reused in {path}')
            seen.add(key)
            # A copied run has new inodes but keeps the original guest export.
            receipt = path/'latency-export.json.gz'
            if not receipt.is_file():
                continue
            raw = json.loads(gzip.decompress(receipt.read_bytes())).get('raw')
            if raw in exports:
                parser.error(f'--paired-summary requires distinct guest exports, reused in {path}')
            if raw:
                exports.add(raw)
    if args.replay and args.baseline:
        counts = len(args.replay), len(args.baseline)
        if min(counts) > 1 and counts[0] != counts[1]:
            parser.error('repeat --replay and --baseline equally or supply a single run on one side')
    baselines = [read_run(path) for path in args.baseline] if args.baseline else [None]
    if args.replay:
        runs = [read_run(path) for path in args.replay]
        report = reports(runs, baselines, args.labels)
        if args.paired_summary:
            report += '\n' + paired_summary(runs, baselines, args.labels)
        print(report, end='')
        return
    image = args.image.resolve(strict=True)
    out = args.output.resolve()
    if out.exists():
        parser.error(f'--output must be a fresh directory: {out}')
    config = dict(scope='cgroup', cpus=4, memory_mib=2048, rounds=ROUNDS, warmup=WARMUP, calls=CALLS)
    check_config(config, baselines[0])
    # All baselines for a single boot must agree even on the guest CPU.
    for baseline in baselines[1:]:
        check_config(baseline['config'], baselines[0])
    with tempfile.TemporaryDirectory(dir='/var/tmp') as scratch:
        work = Path(scratch)
        files = prepare(work)
        if args.prepare_only:
            return
        out.mkdir(parents=True)
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        # A prebuilt image and a shared library may both predate this checkout.
        run = dict(revision=revision, image=str(image), config=config, input_revisions=revisions,
                   host_cpu_affinity=sorted(os.sched_getaffinity(0)))
        (out/'run.json').write_text(json.dumps(run, indent=2)+'\n')
        launch = f"""set -e
/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/pair
echo 0 > /sys/fs/cgroup/pair/cgroup.procs
LD_LIBRARY_PATH=/ /bench {ROUNDS+WARMUP} {CALLS} > /output/times.csv 2> /output/bench.log
"""
        guest(work, out, image, files, launch, 'latency', cpus=config['cpus'],
              memory_mib=config['memory_mib'], timeout_seconds=240, retire_staging=True,
              record_placement=True)

    run = read_run(out)
    (out/'summary.json').write_text(json.dumps(run, indent=2)+'\n')
    report = reports([run], baselines, args.labels)
    (out/'benchmark.md').write_text(report)
    print(report, end='')


if __name__ == '__main__':
    main()
