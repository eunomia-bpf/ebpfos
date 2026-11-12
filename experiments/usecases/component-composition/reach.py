"""Count which eligible holders' entries a continuing application reaches.

Every entry method of every holder that discovery marked eligible (global
binding scope) gets one kprobe in a KVM guest of the tree's Native image.
The guest mounts the experiment's ext4 loop disk and runs the same
unmodified BusyBox application the live run uses (workload.sh) for a fixed
time; kprobe_profile then gives each entry's hit count. Holders, classes and
closure sizes come from the discovery output; no function name is listed.

usage (queue: python3 -m tools.jobs submit --kvm --lane COORD -- ...):
  python3 experiments/usecases/component-composition/reach.py --tree T --out DIR [--seconds 30]
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402

CLASSES = (('/fs/', 'file_systems'), ('/net/', 'network'), ('/drivers/', 'drivers'),
           ('/kernel/sched/', 'scheduler'))


def holder_class(files):
    """The report's source-family rule: one family for all holder sources, else mixed."""
    groups = {next((name for path, name in CLASSES if path in '/'+file), 'other') if file else 'unknown'
              for file in files}
    return groups.pop() if len(groups) == 1 else 'mixed'


def eligible(tree, scope='components'):
    """Eligible holders of one discovery scope with class and closure size."""
    inputs = tree/'inputs'
    sources = {row['function']: row['file'] for row in
               csv.DictReader((inputs/scope/'function-sources.csv').open())}
    rows = []
    for row in csv.DictReader((inputs/scope/'components.csv').open()):
        if row['replaceable'] != 'True':
            continue
        holders = json.loads(row['holder_functions'])
        rows.append(dict(id=row['id'], kind=row['kind'], members=int(row['members']),
                         entry_points=int(row['entry_points']), holders=holders,
                         family=holder_class([sources.get(name, '') for name in holders])))
    return rows


LAUNCH = '''exec 2>/output/launch.stderr
set -e
/bin/busybox mkdir -p /data /sys/kernel/tracing
/bin/busybox mount -t tracefs nodev /sys/kernel/tracing
/bin/busybox ifconfig lo 127.0.0.1 up
set +e
# Definitions go in by append, not one open per definition: each '>>' reopens
# the tracefs file, and a BusyBox shell doing 27,000 of them never finishes
# inside the guest's window. The kernel's parser stops at the first definition
# it refuses (trace_parse_run_command returns at the first failing createfn),
# which would drop every later holder because of one symbol. So each append is
# a chunk, the definitions the file gained say how far it got, and the one
# definition after that point is named and skipped once.
total=$(/bin/busybox wc -l < /entries.txt)
index=0
step=2000
installs=0
: > /output/probes.txt
: > /output/skipped.txt
: > /output/install.err
while [ "$index" -lt "$total" ] && [ "$installs" -lt 10000 ]; do
 installs=$((installs + 1))
 left=$((total - index))
 size=$step
 [ "$left" -lt "$size" ] && size=$left
 /bin/busybox tail -n +$((index + 1)) /entries.txt | /bin/busybox head -n "$size" |
  /bin/busybox awk -v base="$index" '{{ print (base + NR - 1) " " $0 }}' > /output/chunk
 /bin/busybox awk '{{ print "p:reach_" $1 " " substr($0, length($1) + 2) }}' /output/chunk > /output/defs
 before=$(/bin/busybox wc -l < /sys/kernel/tracing/kprobe_events)
 /bin/busybox cat /output/defs >> /sys/kernel/tracing/kprobe_events 2>> /output/install.err
 after=$(/bin/busybox wc -l < /sys/kernel/tracing/kprobe_events)
 gained=$((after - before))
 [ "$gained" -gt 0 ] && /bin/busybox head -n "$gained" /output/chunk >> /output/probes.txt
 index=$((index + gained))
 if [ "$index" -lt "$total" ] && [ "$gained" -lt "$size" ]; then
  name=$(/bin/busybox tail -n +$((index + 1)) /entries.txt | /bin/busybox head -n 1)
  echo "$index $name" >> /output/skipped.txt
  index=$((index + 1))
 fi
done
/bin/busybox wc -l < /sys/kernel/tracing/kprobe_events > /output/installed.txt
# The device work happens inside the probe window, so a block driver's setup
# and teardown paths are counted rather than missed. A second loop device is
# attached, written through and detached once per round.
/bin/busybox dd if=/dev/zero of=/loop.img bs=1M count=8 2>/dev/null
echo 1 > /sys/kernel/tracing/events/kprobes/enable
/bin/busybox losetup /dev/loop0 /disk.img
/bin/busybox mount -t ext4 /dev/loop0 /data
for round in 1 2 3; do
 /bin/busybox losetup /dev/loop1 /loop.img
 /bin/busybox dd if=/dev/zero of=/dev/loop1 bs=4k count=32 2>/dev/null
 /bin/busybox dd if=/dev/loop1 of=/dev/null bs=4k count=32 2>/dev/null
 /bin/busybox losetup -d /dev/loop1
done
/bin/busybox sh /workload.sh /data {seconds} > /output/workload.out 2> /output/workload.err
echo 0 > /sys/kernel/tracing/events/kprobes/enable
/bin/busybox cat /sys/kernel/tracing/kprobe_profile > /output/kprobe_profile
/bin/busybox umount /data
/bin/busybox losetup -d /dev/loop0
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seconds', type=int, default=30)
    parser.add_argument('--scope', default='components',
                        help='discovery scope whose eligible holders are probed')
    args = parser.parse_args()
    tree = args.tree.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = eligible(tree, args.scope)
    functions = sorted({name for row in rows for name in row['holders']})
    (args.out/'entries.txt').write_text(''.join(name+'\n' for name in functions))
    disk = tree/'inputs/workloads/e7/lower.img'
    subprocess.run(['make', '-f', str(ROOT/'runtime/measure/Makefile'), 'T='+str(tree), str(disk)], check=True)
    files = {'entries.txt': args.out/'entries.txt', 'disk.img': disk,
             'workload.sh': Path(__file__).with_name('workload.sh')}
    guest(args.out/'staging', args.out, tree/'inputs/native.bzImage', files,
          LAUNCH.format(seconds=args.seconds), 'guest', memory_mib=2048,
          # Probe installation time grows with the pool: the view catalog has
          # 27,006 eligible holders, and 300 install in well under a second
          # while 27,000 take minutes. The window covers install plus the
          # workload, which is args.seconds.
          timeout_seconds=args.seconds+1800, retire_staging=True)

    def read(name):
        return gzip.decompress((args.out/'guest'/(name+'.gz')).read_bytes()).decode()
    probes = dict(line.split(' ', 1) for line in read('probes.txt').splitlines())
    hits = {}
    for line in read('kprobe_profile').splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0].startswith('reach_'):
            hits[probes[fields[0].removeprefix('reach_')]] = int(fields[1])
    with (args.out/'reach.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['holder', 'kind', 'family', 'members', 'entry_points', 'probed_entries',
                         'reached_entries', 'entry_hits'])
        for row in sorted(rows, key=lambda r: (r['family'], -r['members'], r['id'])):
            probed = [name for name in row['holders'] if name in hits]
            writer.writerow([row['id'], row['kind'], row['family'], row['members'], row['entry_points'],
                             len(probed), sum(hits[name] > 0 for name in probed),
                             sum(hits[name] for name in probed)])
    print(json.dumps(dict(eligible=len(rows), entries=len(functions), probed=len(hits),
                          reached=sum(value > 0 for value in hits.values()),
                          installed=read('installed.txt').strip(),
                          skipped=read('skipped.txt').splitlines(),
                          launch_rc=read('launch.rc').strip())))


if __name__ == '__main__':
    main()
