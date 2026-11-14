"""Where does a workload spend execution time? Sample the guest's vCPUs.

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
from concurrent.futures import ThreadPoolExecutor
import json
import re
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


def nginx_launch(seconds):
    from experiments.perf.attribution.applications import launch_for
    launch=launch_for(('nginx',),'sqlite',5,seconds,1000000)
    command=f'wrk --latency -t4 -c32 -d{seconds}s http://127.0.0.1:8080/ > /output/nginx.txt 2>&1'
    before='/bin/busybox cat /proc/kallsyms > /output/kallsyms\n/bin/busybox echo PERF_ATTRIBUTION_START > /dev/console\n'
    return launch.replace(command,before+command)


def record_inputs(tree, output, cpus, extra=()):
    """Record paths, sizes and make timestamps for the measured inputs."""
    paths = [tree/'inputs'/name for name in (
        'native.bzImage', 'aot.bzImage', 'native.vmlinux', 'aot.vmlinux',
        'feature-bits.tsv', 'export/bound-manifest.json')]
    paths += [tree/'build/.config', tree/'compiler/bpf-codegen', Path(__file__), *extra]

    def identity(path):
        path = Path(path).resolve()
        if not path.is_file():
            return dict(path=str(path), missing=True)
        stat = path.stat()
        return dict(path=str(path), bytes=stat.st_size, mtime_ns=stat.st_mtime_ns)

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
    parser.add_argument('--workload', choices=sorted([*LOOPS,'nginx']), required=True)
    parser.add_argument('--count', type=int, help='loop count; nginx uses timed seconds (default120)')
    parser.add_argument('--applications',type=Path,help='shared static bundle for nginx')
    parser.add_argument('--cpus',default='0-3')
    parser.add_argument('--resume',action='store_true',help='reanalyze retained RIP samples; run missing arms')
    parser.add_argument('--samples', type=int, default=400)
    parser.add_argument('--interval', type=float, default=0.1)
    parser.add_argument('--delay', type=float, default=3)
    parser.add_argument('--timeout', type=int, default=900)
    args = parser.parse_args()
    tree = args.tree.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    image = tree/'inputs'/(args.image+'.bzImage')
    subprocess.run(['taskset','-cp',args.cpus,str(__import__('os').getpid())],check=True,stdout=subprocess.DEVNULL)
    count = args.count or {'fork': 300000, 'pread': 300, 'nginx':120}[args.workload]
    files={'low-level':tree/'inputs/workloads/low-level'}
    if args.workload=='nginx':
        if args.applications is None:
            parser.error('nginx attribution needs --applications')
        from experiments.perf.attribution.applications import application_files
        files=application_files(args.applications.resolve(),('nginx',),'sqlite')
        launch=nginx_launch(count)
    else:
        launch = LAUNCH.format(loop=LOOPS[args.workload].format(count=count), count=count)
    replay=args.resume and (args.out/'rips-raw.txt').is_file()
    if replay:
        rips=[int(line,16) for line in (args.out/'rips-raw.txt').read_text().splitlines()]
        kallsyms=args.out/'kallsyms'
    else:
        record_inputs(tree,args.out,args.cpus,extra=(Path(__file__),*files.values()))
        subprocess.run(['bash', '-n'], input=launch, text=True, check=True)
        rips, stop, started = [], threading.Event(), threading.Event()
        serial_seen=bytearray()
        def serial_callback(process, data):
            serial_seen.extend(data)
            if b'PERF_ATTRIBUTION_START' in serial_seen:
                started.set()
            del serial_seen[:-256]
        def collect(socket):
            if args.workload=='nginx':
                while not stop.is_set() and not started.wait(.5):
                    pass
            if not stop.is_set():
                sample_rips(socket,args.samples,args.delay,rips,stop,args.interval)
        with tempfile.TemporaryDirectory(prefix='attribution-', dir='/var/tmp') as control:
            socket = Path(control)/'control'
            sampler = threading.Thread(target=collect, daemon=True,args=(socket,))
            sampler.start()
            work = Path(control)/'work'
            work.mkdir()
            try:
                guest(work, args.out, image, files, launch, 'run',
                      memory_mib=2048, timeout_seconds=args.timeout, retire_staging=False,staging_root=args.out/'staging',
                      on_serial=serial_callback if args.workload=='nginx' else None,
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
    if not replay:
        (args.out/'rips-raw.txt').write_text(''.join('%x\n' % rip for rip in rips))
    with (args.out/'rips.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['symbol', 'samples'])
        writer.writerows(counts.most_common())
    idle = ('native_safe_halt', 'default_idle', 'arch_cpu_idle', 'do_idle', 'default_idle_call', 'acpi_safe_halt')
    busy = Counter({name: n for name, n in counts.items() if name not in idle})
    if args.workload=='nginx':
        text=gzip.decompress((args.out/'run/nginx.txt.gz').read_bytes()).decode()
        responses=int(re.search(r'(\d+) requests in ',text)[1])
        rate=float(re.search(r'Requests/sec:\s+([\d.]+)',text)[1])
        elapsed=(str(responses),'0',str(responses/rate))
        if not rips or (not replay and not started.is_set()):
            raise ValueError('nginx timed phase produced no RIP samples')
    else:
        elapsed = gzip.decompress((args.out/'run/elapsed.gz').read_bytes()).decode().split()
    seconds = float(elapsed[2]) - float(elapsed[1])
    (args.out/'elapsed.txt').write_text('%s work units in %.2f s: %.2f us per unit (instrumented)\n' % (elapsed[0], seconds, seconds*1e6/int(elapsed[0])))
    print(json.dumps(dict(image=str(image), workload=args.workload, rips=len(rips), busy=sum(busy.values()),
                          user_or_unknown_samples=sum(n for name,n in counts.items() if name.startswith('0x')),
                          instrumented=True,replayed=replay,
                          iterations=int(elapsed[0]), seconds=seconds,
                          top=busy.most_common(15))))


if __name__ == '__main__':
    main()
