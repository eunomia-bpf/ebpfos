#!/usr/bin/env python3
"""Build and run the upstream scx_simple scheduler against native CFS/EEVDF."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest
from tools.eval.whole_image.scratch_space import allocated, CAP_BYTES, RESERVE_BYTES


def packed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(value if isinstance(value, bytes) else json.dumps(value).encode()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['work', 'out', 'report']:
        p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--source', type=Path, default=ROOT / '.build/wk-link-image/source')
    p.add_argument('--config', type=Path, default=ROOT / '.build/wk-link-image/image/.config')
    p.add_argument('--jobs', type=int, default=4)
    a = p.parse_args()
    w, r, out = a.work.resolve(), a.out.resolve(), a.report.resolve()
    for path in [w, r, out]:path.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PATH='/workspaces/canonical/20261006-2d3e88d9f/native-encoder:' + os.environ['PATH'], TMPDIR=str(w / 'tmp'))
    (w / 'tmp').mkdir(exist_ok=True)
    def command(label, argv):
        if allocated() >= CAP_BYTES - RESERVE_BYTES:
            raise RuntimeError('WK scratch reserve reached before ' + label)
        argv = list(map(str, argv))
        receipt=r/(label+'-exit.json.gz')
        if receipt.exists():
            previous=json.loads(gzip.decompress(receipt.read_bytes()))
            if previous['returncode']==0:return
            suffix='-failed-'+str(time.time_ns())
            for tail in ['-command.json.gz','-exit.json.gz','.log.gz']:
                path=r/(label+tail)
                if path.exists():path.rename(r/(label+suffix+tail))
        packed(r / (label + '-command.json.gz'), dict(argv=argv))
        with gzip.open(r / (label + '.log.gz'), 'wb') as stream:
            process = subprocess.Popen(argv, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            for block in iter(lambda: process.stdout.read(65536), b''):stream.write(block);stream.flush()
            code = process.wait()
        packed(r / (label + '-exit.json.gz'), dict(returncode=code))
        if code:raise RuntimeError(label + ' failed: ' + str(code))
    image = w / 'image';image.mkdir(exist_ok=True)
    if not (image / '.config').exists():
        (image / '.config').write_bytes(a.config.read_bytes())
    packed(r / 'before.config.gz', a.config.read_bytes())
    command('configure-cgroups', [a.source / 'scripts/config', '--file', image / '.config',
        '--enable', 'SCHED_CLASS_EXT', '--enable', 'CGROUPS', '--enable', 'CGROUP_SCHED'])
    make = ['make', '-C', a.source, 'O=' + str(image), 'LLVM=-18', 'LLVM_IAS=1', 'LD=ld.lld-18 --threads=1']
    command('olddefconfig-cgroups', make + ['olddefconfig'])
    if(r/'after.config.gz').exists()and not(r/'after-sched-only.config.gz').exists():
        (r/'after.config.gz').rename(r/'after-sched-only.config.gz')
    packed(r / 'after.config.gz', (image / '.config').read_bytes())
    command('image-build-cgroups', make + ['-j' + str(a.jobs), 'bzImage'])
    (w/'scx').mkdir(exist_ok=True)
    command('scx-build', ['make', '-C', a.source / 'tools/sched_ext', 'O=' + str(w / 'scx'),
        'VMLINUX_BTF=' + str(image / 'vmlinux'), 'LLVM=-18',
        'CLANG=clang-18', '-j2', 'scx_simple'])
    command('scx-static', ['clang-18','-static','-o',w/'scx_simple',
        w/'scx/build/obj/sched_ext/scx_simple.o',w/'scx/build/obj/libbpf/libbpf.a',
        '-lelf','-lz','-lzstd','-lpthread'])
    # Preserve the upstream policy source and loader; no eBPFOS policy rewrite.
    for name in ['scx_simple.c', 'scx_simple.bpf.c']:
        packed(r / (name + '.gz'), (a.source / 'tools/sched_ext' / name).read_bytes())
    command('control-build', ['clang++-18', '-O2', '-static', ROOT / 'experiments/eval/livepatch-tty-20261024/control.cpp', '-o', w / 'control'])
    files = {'scx_simple': w / 'scx_simple', 'control': w / 'control'}
    launch = '''/bin/busybox dd if=/dev/zero of=/tmp/input bs=1048576 count=16 2>/output/input.log
/bin/busybox cat > /tmp/work.sh <<'WORK'
#!/bin/busybox sh
for worker in 1 2 3 4 5 6 7 8; do
 (for iteration in 1 2 3 4; do /bin/busybox sha256sum /tmp/input; done) &
done
wait
WORK
/bin/busybox cat /sys/kernel/sched_ext/state > /output/initial-state
'''
    for cycle in range(6):
        order = ['native', 'sched_ext'] if cycle % 2 == 0 else ['sched_ext', 'native']
        for arm in order:
            label = f'c{cycle:02d}-{arm}'
            if arm == 'sched_ext':
                launch += f'/scx_simple > /output/{label}-policy.log 2>&1 & scheduler=$!\n'
                launch += 'tries=0\nwhile [ "$(/bin/busybox cat /sys/kernel/sched_ext/state)" != enabled ]; do\n tries=$((tries+1)); [ "$tries" -lt 100 ] || exit 1\n /bin/busybox sleep 0.1\ndone\n'
            launch += f'/bin/busybox cat /sys/kernel/sched_ext/state > /output/{label}-state\n'
            launch += f'/control job /output/{label}-job.csv /bin/busybox sh /tmp/work.sh > /output/{label}-digests || exit 1\n'
            if arm == 'sched_ext':
                launch += 'kill -TERM "$scheduler"\nwait "$scheduler" || exit 1\n'
                launch += '[ "$(/bin/busybox cat /sys/kernel/sched_ext/state)" = disabled ] || exit 1\n'
    launch += 'echo 0 > /output/launch.rc\n'
    packed(r / 'launch.sh.gz', launch.encode())
    guest(w, r, image / 'arch/x86/boot/bzImage', files, launch, 'sched-ext', memory_mib=4096,
          timeout_seconds=300, retire_staging=True)
    code = int(gzip.decompress((r / 'sched-ext/launch.rc.gz').read_bytes()))
    packed(r / 'exit.json.gz', dict(returncode=code))
    if code:raise RuntimeError('sched_ext workload failed; retained raw')
    report(a)


def report(a):
    r=a.out.resolve();out=a.report.resolve();out.mkdir(parents=True,exist_ok=True)
    import csv, io, statistics
    rows = []; costs = {};known_digests=set()
    for path in sorted((r / 'sched-ext').glob('*-job.csv.gz')):
        name = path.name.removesuffix('-job.csv.gz');cycle, arm = name.split('-', 1)
        row = next(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
        if int(row['wait_status']):raise RuntimeError('scheduler workload failed: ' + name)
        expected = 'enabled' if arm == 'sched_ext' else 'disabled'
        state = gzip.decompress((r / 'sched-ext' / (name + '-state.gz')).read_bytes()).decode().strip()
        if state != expected:raise RuntimeError('unexpected scheduler state: ' + state)
        digests = gzip.decompress((r / 'sched-ext' / (name + '-digests.gz')).read_bytes()).splitlines()
        if len(digests) != 32 or len(set(digests)) != 1:raise RuntimeError('incomplete/mismatched digest workload')
        known_digests.update(digests)
        costs[cycle, arm] = int(row['wall_ns'])
        for metric in ['wall_ns', 'cpu_ns']:
            rows.append(dict(cycle=cycle, arm=arm, metric=metric, value=row[metric], source=str(path.relative_to(ROOT))))
    if len(known_digests)!=1:raise RuntimeError('digest differs between workload arms')
    ratios = []
    for cycle in range(6):
        key = f'c{cycle:02d}';ratio = costs[key, 'sched_ext'] / costs[key, 'native'];ratios.append(ratio)
        rows.append(dict(cycle=key, arm='sched_ext', metric='wall_ratio', value=ratio, source=str(r.relative_to(ROOT))))
    with (out / 'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['cycle', 'arm', 'metric', 'value', 'source'], lineterminator='\n');writer.writeheader();writer.writerows(rows)
    (out / 'config.json').write_text(json.dumps(dict(raw=str(r.relative_to(ROOT)), cycles=6,
        source=str(a.source), requested_config=['SCHED_CLASS_EXT=y','CGROUPS=y','CGROUP_SCHED=y']), indent=2) + '\n')
    (out / 'analysis.md').write_text(f'One real KVM guest runs the upstream scx_simple weighted-vtime policy and native Linux scheduling in six alternating paired cycles. Each arm runs eight workers hashing a 16 MiB file four times; all 384 digest outputs match and scheduler-state readback confirms every attach and restoration. Median paired workload wall-time ratio is {statistics.median(ratios):.4f}; this is a workload result, with no individual-call overhead, switch-latency or process-isolation claim. This separately configured image enables SCHED_CLASS_EXT and cgroup scheduling required by the upstream loader; it does not change the canonical census image. Raw `{r.relative_to(ROOT)}/`; [CSV](results.csv).\n')


if __name__ == '__main__':
    main()
