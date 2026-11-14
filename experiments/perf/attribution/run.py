"""Where does a workload spend its instructions? Sample the guest's vCPUs.

Boots the tree's Native or compiled (aot) image, runs one workload in a loop and
reads every vCPU's instruction pointer through QMP while it runs
(tools/kvm_guest/rip_sampler.py). Samples are counted by symbol of that boot's own
/proc/kallsyms, which names JIT programs too, so the compiled image's extra time can
be set against the same workload on the Native base.

workloads: fork (fork, exit, wait of an empty subshell), pread (the shared
low-level file-read workload).
usage (queue: python3 -m tools.jobs submit --kvm --lane CORE -- ...):
  python3 experiments/perf/attribution/run.py --tree T --out DIR --image native|aot
      --workload fork|pread [--samples 3000 --interval 0.1 --delay 20]
"""
import argparse
import csv
import gzip
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402
from tools.kvm_guest.rip_sampler import sample_rips, symbols_of  # noqa: E402

LOOPS = {
    'fork': 'i=0\nwhile [ $i -lt {count} ]; do ( : ); i=$((i+1)); done\n',
    'pread': 'i=0\nwhile [ $i -lt {count} ]; do /low-level file-read > /dev/null; i=$((i+1)); done\n',
}
LAUNCH = '''exec 2>/output/controller.stderr
set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /tmp
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox cat /proc/kallsyms > /output/kallsyms
read start _ < /proc/uptime
{loop}
read end _ < /proc/uptime
echo "{count} $start $end" > /output/elapsed
/bin/busybox dmesg > /output/dmesg
'''



def record_inputs(tree, output, cpus, extra=()):
    """Retain the exact pair, compiler and manifest identities before booting."""
    paths = [tree/'inputs'/name for name in (
        'native.bzImage', 'aot.bzImage', 'native.vmlinux', 'aot.vmlinux',
        'feature-bits.tsv', 'export/bound-manifest.json')]
    paths += [tree/'build/.config', tree/'compiler/bpf-codegen', Path(__file__), *extra]

    def identity(path):
        path = Path(path).resolve()
        if not path.is_file():
            return dict(path=str(path), missing=True)
        stat = path.stat()
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        return dict(path=str(path), bytes=stat.st_size, mtime_ns=stat.st_mtime_ns,
                    sha256=digest)

    with ThreadPoolExecutor() as pool:
        artifacts = list(pool.map(identity, paths))
    output.mkdir(parents=True, exist_ok=True)
    # Reusing a run name must not replace the previous measurement identity.
    with (output/'inputs.json').open('x') as stream:
        json.dump(dict(tree=str(tree), cpus=cpus, artifacts=artifacts), stream, indent=2)
        stream.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--image', choices=('native', 'aot'), required=True)
    parser.add_argument('--workload', choices=sorted(LOOPS), required=True)
    parser.add_argument('--count', type=int, help='loop count (fork 300000, pread 300)')
    parser.add_argument('--samples', type=int, default=400)
    parser.add_argument('--interval', type=float, default=0.1)
    parser.add_argument('--delay', type=float, default=3)
    parser.add_argument('--timeout', type=int, default=900)
    args = parser.parse_args()
    tree = args.tree.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    image = tree/'inputs'/(args.image+'.bzImage')
    count = args.count or {'fork': 300000, 'pread': 300}[args.workload]
    launch = LAUNCH.format(loop=LOOPS[args.workload].format(count=count), count=count)
    subprocess.run(['bash', '-n'], input=launch, text=True, check=True)
    rips, stop = [], threading.Event()
    with tempfile.TemporaryDirectory(prefix='attribution-', dir='/var/tmp') as control:
        socket = Path(control)/'control'
        sampler = threading.Thread(target=sample_rips, daemon=True,
                                   args=(socket, args.samples, args.delay, rips, stop, args.interval))
        sampler.start()
        work = Path(control)/'work'
        work.mkdir()
        try:
            guest(work, args.out, image, {'low-level': tree/'inputs/workloads/low-level'}, launch, 'run',
                  memory_mib=2048, timeout_seconds=args.timeout, retire_staging=True,
                  extra_qemu_args=['-qmp', f'unix:{socket},server=on,wait=off'])
        finally:
            stop.set()
            sampler.join(timeout=30)
    kallsyms = args.out/'kallsyms'
    kallsyms.write_bytes(gzip.decompress((args.out/'run/kallsyms.gz').read_bytes()))
    starts, names = symbols_of(kallsyms=kallsyms)
    import bisect
    from collections import Counter
    counts = Counter()
    for rip in rips:
        index = bisect.bisect_right(starts, rip) - 1
        counts[names[index] if index >= 0 else hex(rip)] += 1
    (args.out/'rips-raw.txt').write_text(''.join('%x\n' % rip for rip in rips))
    with (args.out/'rips.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['symbol', 'samples'])
        writer.writerows(counts.most_common())
    idle = ('native_safe_halt', 'default_idle', 'arch_cpu_idle', 'do_idle', 'default_idle_call', 'acpi_safe_halt')
    busy = Counter({name: n for name, n in counts.items() if name not in idle})
    elapsed = gzip.decompress((args.out/'run/elapsed.gz').read_bytes()).decode().split()
    seconds = float(elapsed[2]) - float(elapsed[1])
    (args.out/'elapsed.txt').write_text('%s iterations in %.2f s: %.2f us each\n' % (elapsed[0], seconds, seconds*1e6/int(elapsed[0])))
    print(json.dumps(dict(image=str(image), workload=args.workload, rips=len(rips), busy=sum(busy.values()),
                          iterations=int(elapsed[0]), seconds=seconds,
                          top=busy.most_common(15))))


if __name__ == '__main__':
    main()
