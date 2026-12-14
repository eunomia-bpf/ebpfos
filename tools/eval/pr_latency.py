"""Time the diagnostic pair in one guest and compare two retained runs."""
import argparse
import csv
import gzip
import io
import json
from math import isfinite
from pathlib import Path
from statistics import median
import subprocess
import tempfile

from tools import toolchain
from tools.eval.workloads.applications import runtime_dependencies
from tools.kvm_guest import guest

ROOT = Path(__file__).resolve().parents[2]
WARMUP = 2
ROUNDS = 10
CALLS = 200_000
METRICS = {
    'ordinary': 'Ordinary getpid before publication (ns/call)',
    'active': 'Ordinary getpid with unrelated pair active (ns/call)',
    'safe': 'Safe component load and verification (ns)',
    'livepatch': 'Livepatch component load and verification (ns)',
    'publish': 'Safe two-entry publication (ns)',
    'rollback': 'Safe two-entry rollback (ns)',
}


def prepare(work):
    lib = toolchain.path('libcomponent.so')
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
    subprocess.run(['clang-18', '-O2', '-g', '-target', 'bpf', *includes,
                    '-c', ROOT/'runtime/tests/component_cgroup_versions.bpf.c',
                    '-o', pair], check=True)
    files['pair.o'] = pair
    return files


def summarize(raw):
    rows = list(csv.DictReader(io.StringIO(raw)))
    if [int(r['round']) for r in rows] != list(range(ROUNDS + WARMUP)):
        raise ValueError('missing or out-of-order rounds')
    samples = {k: [float(r[k]) for r in rows] for k in METRICS}
    if any(not isfinite(x) or x <= 0 for values in samples.values() for x in values):
        raise ValueError('expected finite positive timings')
    return {k: median(values[WARMUP:]) for k, values in samples.items()}


def table(current, baseline):
    lines = ['| Benchmark / metric | `main` | this PR | change |', '| --- | --- | --- | --- |']
    for key, title in METRICS.items():
        value = current[key]
        if baseline is None:
            lines.append(f'| {title} | {value:.2f} | — | — |')
        else:
            old = baseline[key]
            lines.append(f'| {title} | {old:.2f} | {value:.2f} | {(value/old-1):+.2%} |')
    return '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--baseline', type=Path, help='previous run directory')
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()
    image = args.image.resolve(strict=True)
    out = args.output.resolve()
    baseline = None
    if args.baseline:
        baseline = json.loads((args.baseline/'summary.json').read_text())
    with tempfile.TemporaryDirectory(dir='/var/tmp') as scratch:
        work = Path(scratch)
        files = prepare(work)
        if args.prepare_only:
            return
        out.mkdir(parents=True)
        config = dict(scope='cgroup', cpus=4, memory_mib=2048, rounds=ROUNDS, warmup=WARMUP, calls=CALLS)
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        run = dict(revision=revision, image=str(image), config=config)
        (out/'run.json').write_text(json.dumps(run, indent=2)+'\n')
        launch = f"""set -e
/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/pair
echo 0 > /sys/fs/cgroup/pair/cgroup.procs
LD_LIBRARY_PATH=/ /bench {ROUNDS+WARMUP} {CALLS} > /output/times.csv 2> /output/bench.log
"""
        guest(work, out, image, files, launch, 'latency', cpus=config['cpus'],
              memory_mib=config['memory_mib'], timeout_seconds=240, retire_staging=True)

    def read(name):
        return gzip.decompress((out/'latency'/(name+'.gz')).read_bytes()).decode()

    if int(read('launch.rc')):
        raise RuntimeError(read('bench.log')[-2000:])
    config['cpu'] = next(line.split(':', 1)[1].strip() for line in read('cpuinfo').splitlines()
                         if line.startswith('model name'))
    run.update(kernel=read('version').strip(), medians=summarize(read('times.csv')))
    (out/'summary.json').write_text(json.dumps(run, indent=2)+'\n')
    if baseline and config != baseline['config']:
        raise ValueError('guest configuration or sample counts differ')
    report = table(run['medians'], baseline['medians'] if baseline else None)
    (out/'benchmark.md').write_text(report)
    print(report, end='')


if __name__ == '__main__':
    main()
