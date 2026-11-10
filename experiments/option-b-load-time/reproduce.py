"""Load named export objects in one KVM guest and sample the loading tasks.

The guest runs the tree's image_export on the named objects, as the export
rule does. Every INTERVAL seconds a sampler in the guest appends, for each
image_export process, /proc/PID/stat (user and system ticks) and
/proc/PID/stack (the task's kernel stack) to /output/samples.txt. A task
that runs in the kernel shows no stack there, so with --rip-samples the host
also reads every vCPU's instruction pointer through QMP and counts them by
kernel symbol (rips.csv). The kernel is the tree's Native image unless
--kernel-image names another one.

usage (queue: python3 -m tools.jobs submit --kvm --lane COORD -- ...):
  python3 experiments/option-b-load-time/reproduce.py --tree T --output DIR \
      [--kernel-image bzImage --vmlinux vmlinux] [--interval 10] [--samples 60]
      [--rip-samples N --rip-delay S] OBJECT...
"""
import argparse
import bisect
import csv
import gzip
import json
import re
import subprocess
import sys
import tempfile
import threading
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402

LAUNCH = '''/image_export /image.tsv /output/objects > /output/export.stdout 2> /output/export.stderr &
loader=$!
tick=0
while kill -0 $loader 2>/dev/null && [ $tick -lt {samples} ]; do
 /bin/busybox sleep {interval}
 tick=$((tick + 1))
 for task in $(/bin/busybox pidof image_export); do
  echo "sample $tick seconds $((tick * {interval})) task $task" >> /output/samples.txt
  /bin/busybox cat /proc/$task/stat >> /output/samples.txt 2>&1
  /bin/busybox cat /proc/$task/stack >> /output/samples.txt 2>&1
 done
 echo "sampler $tick"
done
if kill -0 $loader 2>/dev/null; then
 echo running > /output/export.rc
else
 wait $loader
 echo $? > /output/export.rc
fi
/bin/busybox dmesg > /output/kernel.log
'''


def objects_of(tree, names):
    """The plan lines and input files of NAMES from the tree's export batches."""
    lines, files = [], {}
    for batch in sorted((tree/'inputs/export').glob('batch-*')):
        known = json.loads((batch/'files.json').read_text())
        for line in (batch/'image.tsv').read_text().splitlines():
            fields = line.split('\t')
            if fields[0] in names:
                lines.append(line)
                for name in (fields[0], fields[4]):
                    if name != '-':
                        files[name] = known[name]
        if 'field-authority.tsv' in known:
            files['field-authority.tsv'] = known['field-authority.tsv']
    return lines, files


def samples(path):
    """One row per task sample: seconds, task, state, user and system ticks, stack."""
    rows, current = [], None
    for line in gzip.decompress(path.read_bytes()).decode(errors='replace').splitlines():
        if line.startswith('sample '):
            words = line.split()
            current = dict(seconds=int(words[3]), task=int(words[5]), state='', utime='', stime='', stack=[])
            rows.append(current)
        elif current is not None and line.startswith(str(current['task'])+' ('):
            fields = line.rsplit(') ', 1)[1].split()
            current.update(state=fields[0], utime=int(fields[11]), stime=int(fields[12]))
        elif current is not None and line.startswith('['):
            current['stack'].append(line.split('] ', 1)[-1])
    return rows


def sample_rips(path, count, delay, found, stop):
    """Read every vCPU's RIP COUNT times, twice a second, after DELAY seconds."""
    from tools.kvm_guest.memory import QMP
    if stop.wait(delay):
        return
    try:
        qmp = QMP(path)
    except OSError:
        return
    try:
        for _ in range(count):
            if stop.wait(0.5):
                break
            text = qmp.command('human-monitor-command', {'command-line': 'info registers -a'})
            found.extend(int(value, 16) for value in re.findall(r'RIP=([0-9a-f]{16})', text))
    except (OSError, RuntimeError):
        pass
    finally:
        try:
            qmp.close()
        except OSError:
            pass


def symbolize(vmlinux, rips):
    """Count instruction pointers by the kernel function that holds them."""
    starts, names = [], []
    for line in subprocess.run(['nm', '-n', str(vmlinux)], capture_output=True, text=True,
                               check=True).stdout.splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[1] in 'tTwW':
            starts.append(int(fields[0], 16))
            names.append(fields[2])
    counts = Counter()
    for rip in rips:
        index = bisect.bisect_right(starts, rip) - 1
        counts[names[index] if index >= 0 else hex(rip)] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--kernel-image', type=Path)
    parser.add_argument('--interval', type=int, default=10)
    parser.add_argument('--samples', type=int, default=60)
    parser.add_argument('--memory-mib', type=int, default=4096)
    parser.add_argument('--vmlinux', type=Path)
    parser.add_argument('--rip-samples', type=int, default=0)
    parser.add_argument('--rip-delay', type=int, default=60)
    parser.add_argument('objects', nargs='+')
    args = parser.parse_args()
    lines, files = objects_of(args.tree, set(args.objects))
    missing = set(args.objects) - {line.split('\t')[0] for line in lines}
    if missing:
        raise SystemExit('objects absent from the tree export plan: '+' '.join(sorted(missing)))
    args.output.mkdir(parents=True, exist_ok=True)
    image = args.kernel_image or args.tree/'inputs/native.bzImage'
    with tempfile.TemporaryDirectory(prefix='option-b-', dir=args.output) as temporary:
        work = Path(temporary)
        (work/'image.tsv').write_text(''.join(line+'\n' for line in lines))
        supplied = dict(files, **{'image.tsv': str(work/'image.tsv'),
                                  'image_export': str(args.tree/'inputs/exporter/image_export')})
        launch = LAUNCH.format(interval=args.interval, samples=args.samples)
        rips, stop = [], threading.Event()
        with tempfile.TemporaryDirectory(prefix='qmp-', dir='/var/tmp') as control:
            socket = Path(control)/'control'
            extra = ['-qmp', f'unix:{socket},server=on,wait=off'] if args.rip_samples else []
            sampler = threading.Thread(target=sample_rips, daemon=True,
                                       args=(socket, args.rip_samples, args.rip_delay, rips, stop))
            if args.rip_samples:
                sampler.start()
            try:
                guest(work, args.output, image, supplied, launch, 'run', memory_mib=args.memory_mib,
                      timeout_seconds=args.interval*args.samples+600, retire_staging=True,
                      extra_qemu_args=extra)
            finally:
                stop.set()
                if args.rip_samples:
                    sampler.join(timeout=30)
    if rips:
        counts = symbolize(args.vmlinux or args.tree/'inputs/native.vmlinux', rips)
        with (args.output/'rips.csv').open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['symbol', 'samples'])
            writer.writerows(counts.most_common())
    rows = samples(args.output/'run/samples.txt.gz')
    with (args.output/'samples.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['seconds', 'task', 'state', 'utime_ticks', 'stime_ticks', 'stack'])
        for row in rows:
            writer.writerow([row['seconds'], row['task'], row['state'], row['utime'], row['stime'],
                             ' < '.join(frame.split('+')[0] for frame in row['stack'])])
    rc = gzip.decompress((args.output/'run/export.rc.gz').read_bytes()).decode().strip()
    print(json.dumps(dict(image=str(image), objects=args.objects, export_rc=rc, samples=len(rows),
                          rips=len(rips))))


if __name__ == '__main__':
    main()
