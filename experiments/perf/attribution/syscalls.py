"""Per-syscall cost on Native and the compiled image, one boot per image.

Runs `syscall-bench` (experiments/perf/attribution/syscall-bench.c) once per
mode inside each image's own guest, with the same binary and the same
iteration counts, and prints the two images side by side. Each mode is one
number: nanoseconds for the whole loop, so the driver can report per-call
cost, the ratio, and nothing it did not measure.

One boot per image rather than one per mode: the modes do not interact, and a
boot costs a minute while a mode costs seconds. Both images boot the same
kernel configuration with the same RAM, CPU count and pinned vCPUs.

usage (heavy group, one job):
  python3 experiments/perf/attribution/syscalls.py --tree T --run NAME
"""
import argparse
import csv
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402

HERE = Path(__file__).resolve().parent
# Iterations per mode: enough that one call is a small part of the whole, few
# enough that a mode finishes in seconds under the guest's 4 vCPUs.
MODES = {
    'getpid': 200000,
    'mmap': 20000,
    'exec': 2000,
    'read': 100000,
    'write': 200000,
    'pipe': 50000,
    'socket': 50000,
}
LAUNCH = '''exec 2>/output/controller.stderr
set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /tmp /data
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox dd if=/dev/zero of=/tmp/payload bs=64k count=1 2> /dev/null
{loops}
echo done > /output/done
/bin/busybox dmesg > /output/dmesg
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--cpus', default='0-3')
    args = parser.parse_args()
    # Pin this process, which QEMU inherits: both arms then share one CPU set.
    subprocess.run(['taskset', '-cp', args.cpus, str(__import__('os').getpid())], check=True,
                   stdout=subprocess.DEVNULL)
    tree = args.tree.resolve()
    raw = tree/'raw/attribution'/args.run
    raw.mkdir(parents=True, exist_ok=True)
    bench = raw/'syscall-bench'
    body = raw/'bench-body'
    subprocess.run(['clang-18', '-static', '-O2', str(HERE/'syscall-bench.c'), '-o', str(bench)], check=True)
    (raw/'body.c').write_text('int main(void) { return 0; }\n')
    subprocess.run(['clang-18', '-static', '-O2', str(raw/'body.c'), '-o', str(body)], check=True)
    # The read mode needs a file that exists in this guest; every mode gets the
    # same environment so a missing variable can never be the difference.
    loops = '\n'.join('BENCH_FILE=/tmp/payload /syscall-bench %s %d > /output/%s.csv'
                      % (mode, count, mode) for mode, count in MODES.items())
    launch = LAUNCH.format(loops=loops)
    subprocess.run(['bash', '-n'], input=launch, text=True, check=True)
    rows = []
    for image in ('native', 'aot'):
        out = raw/image
        out.mkdir(parents=True, exist_ok=True)
        # guest() builds QEMU's argv itself and QEMU inherits this process's
        # affinity, so the whole driver runs pinned and both arms share one CPU
        # set without a wrapper.
        guest(out, out, tree/'inputs'/('native.bzImage' if image == 'native' else 'aot.bzImage'),
              {'syscall-bench': bench, 'bench-body': body}, launch, image,
              memory_mib=2048, staging_root=raw/'staging')
        measured = {}
        for mode in MODES:
            # guest(out, out, ...) writes the run under out/<label>/, and the
            # label is the image name, so its /output sits at out/<image>/.
            import gzip
            packed = out/image/(mode+'.csv.gz')
            if not packed.is_file():
                raise SystemExit('missing %s: the guest did not finish %s' % (packed, mode))
            # "mode,iterations,nanoseconds"
            _, count, elapsed = gzip.decompress(packed.read_bytes()).decode().strip().split(',')
            measured[mode] = int(elapsed)/int(count)
        rows.append(dict(image=image, **{mode: round(measured[mode], 1) for mode in MODES}))
        print(json.dumps(rows[-1]), flush=True)
    table = []
    for mode in MODES:
        native = next(row[mode] for row in rows if row['image'] == 'native')
        aot = next(row[mode] for row in rows if row['image'] == 'aot')
        table.append(dict(mode=mode, native_ns=native, aot_ns=aot,
                          ratio=round(aot/native, 4) if native else None))
    with (raw/'syscalls.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['mode', 'native_ns', 'aot_ns', 'ratio'])
        writer.writeheader()
        writer.writerows(table)
    print(json.dumps(table))


if __name__ == '__main__':
    main()