"""The cost of composition: the same workloads with and without a publication.

The performance work so far compares Native with the compiled image
(`syscalls.py`, `pairs.py`), which measures what replacing the kernel costs. The
composition claim needs the other number: what running *under a published
variant* costs, against the same image running with nothing published.

One boot, one image (the compiled one, since that is what composes). The window
set repeats: each window runs the whole workload set, then the next window runs
it again with the other arm — nothing published, then the three variants
published into one cgroup. The workloads run as a member of that cgroup, so the
published bodies are what serve them. Arms alternate so host drift lands on
both, and the ratio is taken per pair.

The variants are the ones the composition run already published
(`pair.py` output), staged exactly as `scoped.py` stages them, so this measures
the same objects the correctness and composition runs used.

usage: composed.py --tree T --pair DIR/pair.json --run NAME [--pairs 8]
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
from tools.toolchain import path as tool_path  # noqa: E402

HERE = Path(__file__).resolve().parent

MODES = {'getpid': 200000, 'read': 100000, 'write': 200000, 'pipe': 50000, 'socket': 50000,
         'mmap': 20000}
LOW_LEVEL = {'file-write': 20000, 'file-stat': 20000, 'file-fault': 20000}
KV_REQUESTS = 20000
KV_REPEATS = 3


def window(tag, arm, loops, group):
    """One window: join the cgroup, run the set, and (published) leave it."""
    return ('PUBLISH_WINDOW %s %s\n' % (tag, arm) +
            'echo $$ > /sys/fs/cgroup/%s/cgroup.procs\n' % group +
            loops.replace('/output/', '/output/%s-' % tag))


def order(index, offset=0):
    """The arm order of one pair: balanced, not always A then B.

    KOPS (2026-11-13): with every pair running control first, a monotonic
    drift of the host lands entirely on the published arm. ABBA over two pairs
    balances it: pair 0 runs A B, pair 1 runs B A, and the pair-0 and pair-1
    windows are adjacent in time.

    `offset` flips the parity, so a second run can put the published arm in the
    even pairs instead: with 8 pairs half the pairs run published first and
    half second in both cases, but a per-mode arm difference that follows
    *position* rather than arm shows up as a change of which pairs carry it
    (job 1199, 2026-11-16: `socket` is 49.4-49.8 ms whenever the published
    window runs second and 40.6-41.0 ms when it runs first, control steady at
    40.8 ms either way).
    """
    first = ('control', 'published') if (index + offset) % 2 == 0 else ('published', 'control')
    return first


def build(tree, out, pair, pairs, windows, order_offset=0, args_hold='fifo'):
    """The guest script: alternating windows with and without a publication."""
    loops = 'BENCH_FILE=/tmp/payload /syscall-bench getpid 200000 > /output/getpid.csv\n'
    for mode, count in MODES.items():
        if mode == 'getpid':
            continue
        loops += 'BENCH_FILE=/tmp/payload /syscall-bench %s %d > /output/%s.csv\n' % (mode, count, mode)
    loops += '\n'.join('/low-level %s > /output/%s.csv' % (mode, mode) for mode in LOW_LEVEL)
    loops += '\n' + '\n'.join('/kv-server /tmp/kv.sock %d /tmp/payload > /output/kv-%d.csv'
                               % (KV_REQUESTS, repeat) for repeat in range(KV_REPEATS))
    lines = [r'''exec 2>/output/controller.stderr
set -eu
bb=/bin/busybox
say() { $bb printf 'COMPOSED_PERF %s\n' "$1" > /dev/ttyS0 2>/dev/null || :; }
$bb ln -s busybox /bin/sh
$bb stty -F /dev/ttyS0 raw -echo || :
$bb mkdir -p /tmp /sys/fs/cgroup /output
$bb mount -t tmpfs none /tmp
$bb dd if=/dev/zero of=/tmp/payload bs=64k count=1 2> /dev/null
$bb mount -t cgroup2 none /sys/fs/cgroup 2> /output/cgroup.stderr || echo 1 > /output/cgroup.rc
$bb mkdir -p /sys/fs/cgroup/target
say ready
for side in changed image; do
 : > "/$side/image.tsv"
 for index in 0 1 2 3; do
  [ -f "/$side/$index/image.tsv" ] || continue
  $bb sed "s|^|$index/|" "/$side/$index/image.tsv" >> "/$side/image.tsv"
 done
done
say packages-merged
''']
    for index in range(pairs):
        for arm in order(index, order_offset):
            lines.append('$bb printf "COMPOSED_WINDOW %d %s\\n" %d %s > /dev/ttyS0'
                         % (index, arm, index, arm))
            if arm == 'published':
                # The publication's own wall time, kept apart from the window:
                # the steady-state measurement must not contain the switch
                # (KOPS, 2026-11-13). The loader holds its link while the
                # command it was given runs, so it is handed a waiter that
                # `unpub-<n>` releases after the window: an arm that published
                # and then returned immediately would measure nothing
                # published (found 2026-11-16: every earlier composed run left
                # its published arm with no live publication, and `publish`
                # took 0.000 s).
                lines.append('$bb cut -d" " -f1 /proc/uptime > /output/pub-start-%d' % index)
                # The held command blocks on a FIFO read, so it takes no CPU
                # while the window runs. A poll loop was used first and its
                # 50 ms wakeup stole a slice often enough to move `socket`
                # (a 40 ms window) in 4 of 8 pairs of job 1199 and 5 of 8 of
                # 1203, in both arm orders, while control stayed flat.
                if args_hold == 'fifo':
                    lines.append('$bb rm -f /output/gate-%d' % index)
                    lines.append('$bb mkfifo /output/gate-%d' % index)
                    held = '$bb sh -c "read x < /output/gate-%d"' % index
                elif args_hold == 'poll':
                    lines.append('$bb rm -f /output/unpub-%d' % index)
                    held = '$bb sh -c "while [ ! -f /output/unpub-%d ]; do $bb usleep 50000; done"' % index
                elif args_hold == 'sleep':
                    # Nothing releases a sleeping holder, so the loader stays
                    # until its own timeout: `sleep 600` per window made job
                    # 1211 block for ten minutes a window (killed). Kept only
                    # for a run whose windows are expected to be abandoned.
                    held = '$bb sleep 600'
                else:
                    raise SystemExit('unknown --hold %r' % args_hold)
                lines.append('( cd /changed && /image-link --result /output/pub-%d.json '
                             '--jit-metadata --cgroup /sys/fs/cgroup/target image.tsv '
                             '-- %s ) > /output/pub-%d.log 2>&1 &' % (index, held, index))
                # The publication ends when the loader reports the link live,
                # not when the shell spawned it.
                lines.append('while ! $bb grep -q "^linked" /output/pub-%d.log 2>/dev/null; '
                             'do $bb usleep 1000; done' % index)
                lines.append('$bb cut -d" " -f1 /proc/uptime > /output/pub-end-%d' % index)
                lines.append('$bb printf "COMPOSED_PUBLISHED %d\\n" %d > /dev/ttyS0' % (index, index))
            # The workload runs as a member of the target cgroup in both arms,
            # so the only difference between them is whether a variant is
            # published for that cgroup.
            # One shell per window: join the cgroup, then run every workload
            # in it. A window is its own script file so a failure names the
            # workload, not the window.
            body = loops.replace('/output/', '/output/w%d-%s-' % (index, arm))
            window_name = 'window-w%d-%s.sh' % (index, arm)
            (out/window_name).write_text(body)
            windows[window_name] = out/window_name
            lines.append('$bb sh -c "echo \\$\\$ > /sys/fs/cgroup/target/cgroup.procs; '
                         'exec $bb sh /%s"' % window_name)
            lines.append('$bb printf "COMPOSED_DONE %d\\n" %d > /dev/ttyS0' % (index, index))
            if arm == 'published':
                # Release the held loader; its own exit detaches the link.
                lines.append('$bb cut -d" " -f1 /proc/uptime > /output/unpub-start-%d' % index)
                if args_hold == 'fifo':
                    lines.append('$bb printf x > /output/gate-%d' % index)
                elif args_hold == 'poll':
                    lines.append('$bb touch /output/unpub-%d' % index)
                lines.append('wait')
                lines.append('$bb cut -d" " -f1 /proc/uptime > /output/unpub-end-%d' % index)
    lines.append('say done\n')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--pair', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--pairs', type=int, default=8,
                        help='alternating control/published window pairs')
    parser.add_argument('--hold', default='fifo', choices=('fifo', 'poll', 'sleep'),
                        help='how the held command keeps the link live')
    parser.add_argument('--order-offset', type=int, default=0,
                        help='flip which arm runs first in pair 0')
    parser.add_argument('--cpus', default='0-3')
    parser.add_argument('--image', choices=('native', 'aot'), default='aot',
                        help='which image to boot; the published arm loads the '
                             'same four components on either one, so a Native '
                             'run is the second arm of a composed-vs-Native pair')
    parser.add_argument('--kernel-args', default='',
                        help='extra kernel command line; rodata=off skips '
                             'mark_rodata_ro, which the 15:13 aot image traps in')
    args = parser.parse_args()
    args_pairs = args.pairs
    subprocess.run(['taskset', '-cp', args.cpus, str(__import__('os').getpid())], check=True,
                   stdout=subprocess.DEVNULL)
    tree, pair = args.tree.resolve(), json.loads(args.pair.read_text())
    out = tree/'raw'/('composed-perf-' + args.run)
    out.mkdir(parents=True, exist_ok=True)
    bench = out/'syscall-bench'
    kv = out/'kv-server'
    subprocess.run(['clang-18', '-static', '-O2', str(HERE/'syscall-bench.c'), '-o', str(bench)],
                   check=True)
    subprocess.run(['clang-18', '-static', '-O2', '-pthread', str(HERE/'kv-server.c'), '-o', str(kv)],
                   check=True)
    components = pair.get('components') or [pair]
    changed = {component['holder']: next(
        version for version in component['versions']
        if version['release'] != component['versions'][0]['release']) for component in components}
    files = {'syscall-bench': bench, 'kv-server': kv,
             'low-level': tree/'inputs/workloads/low-level',
             'image-link': tool_path('image-link')}
    for index, component in enumerate(components):
        for folder, version in (('changed', changed[component['holder']]),
                                ('image', next(v for v in component['versions']
                                               if v['release'] == component['versions'][0]['release']))):
            package = json.loads((Path(version['candidate'])/'files.json').read_text())
            for name, path in package.items():
                source = Path(path)
                target = 'image.tsv' if name.startswith('image.tsv') else source.name
                files['%s/%d/%s' % (folder, index, target)] = source
    windows = {}
    script = build(tree, out, pair, args.pairs, windows, args.order_offset, args.hold)
    files.update(windows)
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    (out/'launch.sh').write_text(script)
    guest(out/'staging', out, tree/'inputs'/f'{args.image}.bzImage', files, script, 'guest',
          memory_mib=8192, retire_staging=True, timeout_seconds=3600,
          kernel_args=args.kernel_args)
    measured = {}
    for index in range(args.pairs):
        for arm in ('control', 'published'):
            for mode in list(MODES) + list(LOW_LEVEL):
                path = out/'guest'/('w%d-%s-%s.csv.gz' % (index, arm, mode))
                if not path.is_file():
                    raise SystemExit('missing %s' % path)
                import gzip
                row = gzip.decompress(path.read_bytes()).decode().splitlines()[0].split(',')
                # low-level rows are case,checks,value,elapsed_ns; the bench
                # prints mode,iterations,nanoseconds. Reading row[3] for both
                # raised IndexError on every bench mode (2026-11-13).
                elapsed, count = (float(row[3]), int(row[1])) if mode in LOW_LEVEL \
                    else (float(row[2]), int(row[1]))
                measured[(index, arm, mode)] = elapsed/max(1, count)
            samples = []
            for repeat in range(KV_REPEATS):
                path = out/'guest'/('w%d-%s-kv-%d.csv.gz' % (index, arm, repeat))
                _, count, elapsed = gzip.decompress(path.read_bytes()).decode().strip().split(',')
                samples.append(int(elapsed)/int(count))
            measured[(index, arm, 'kv')] = statistics.median(samples)
    # The switch's own cost, reported beside the windows rather than inside
    # them: publication and rollback wall time, per pair.
    switches = []
    for index in range(args.pairs):
        for label, start, end in (('publish', 'pub-start', 'pub-end'),
                                   ('rollback', 'unpub-start', 'unpub-end')):
            # guest() writes every captured file gzipped under guest/, so the
            # names carry .gz; without it the guard never matched and
            # switches.csv was silently absent (found 2026-11-13).
            a = out/'guest'/(start+'-%d.gz' % index)
            b = out/'guest'/(end+'-%d.gz' % index)
            if a.is_file() and b.is_file():
                import gzip
                # /proc/uptime's first field: seconds with centiseconds.
                switches.append(dict(pair=index, switch=label,
                                     seconds=round(float(gzip.decompress(b.read_bytes()).decode().strip())
                                                   - float(gzip.decompress(a.read_bytes()).decode().strip()), 3)))
    # The per-window totals, so an arm difference can be attributed to a
    # window position or to the publication without re-reading the export:
    # `socket` moves 20 % with window order in every run and `file-stat` moved
    # 0.72 in one (jobs 1199/1203/1204/1209, 2026-11-16).
    with (out/'windows.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['pair', 'arm', 'mode', 'nanoseconds'])
        for (index, arm, mode), value in sorted(measured.items()):
            writer.writerow([index, arm, mode, '%.0f' % value])
    if switches:
        with (out/'switches.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(switches[0]))
            writer.writeheader()
            writer.writerows(switches)
        for label in ('publish', 'rollback'):
            times = [row['seconds'] for row in switches if row['switch'] == label]
            if times:
                print('%s: median %.3f s, range %.3f-%.3f s over %d pairs'
                      % (label, statistics.median(times), min(times), max(times), len(times)),
                      flush=True)
    rows = []
    for mode in list(MODES) + list(LOW_LEVEL) + ['kv']:
        ratios = [measured[(i, 'published', mode)]/measured[(i, 'control', mode)]
                  for i in range(args.pairs)]
        rows.append(dict(mode=mode,
                         control_ns=round(statistics.median(measured[(i, 'control', mode)]
                                                            for i in range(args.pairs)), 1),
                         published_ns=round(statistics.median(measured[(i, 'published', mode)]
                                                              for i in range(args.pairs)), 1),
                         ratio=round(statistics.median(ratios), 4),
                         ratio_min=round(min(ratios), 4), ratio_max=round(max(ratios), 4),
                         # A median without its spread cannot be compared with
                         # another run: the same tool gave 0.9965-1.0069 under
                         # a quiet host and 0.95-1.12 medians with cv up to
                         # 0.74 under load 9-12 from other lanes (2026-11-13).
                         ratio_cv=round(statistics.stdev(ratios)/statistics.mean(ratios), 3)
                         if len(ratios) > 1 and statistics.mean(ratios) else None,
                         pairs=args.pairs))
    with (out/'composed.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(rows, indent=1))
    # The run's own noise floor, so a reader can tell a resolvable difference
    # from this run's spread.
    for row in rows:
        if row['ratio_cv'] is not None and row['ratio_cv'] > 0.10:
            print('%s: cv %.2f over %d pairs, so its median is not resolvable at this spread'
                  % (row['mode'], row['ratio_cv'], row['pairs']), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())