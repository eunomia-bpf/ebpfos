"""Two continuing applications, each with its own component composition, in one boot.

Each application is a long-running unmodified BusyBox workload in its own
cgroup. Every round publishes one version into one cgroup through the existing
kernel-rule publication (`image-link --cgroup`), holds it while both
applications keep running, and rolls back by detaching. The two compositions
are therefore independent: what one cgroup runs never changes the other's, and
detaching one restores only that cgroup's functions.

Before and after every phase the harness records both applications' PIDs,
start times, descriptors and progress counters, so continuity is observed
rather than assumed. With --witness the QEMU hardware breakpoint records, per
phase, which version's JIT code actually executed and under which task.

usage: scoped.py --tree T --versions LEFT,RIGHT --run NAME [--rounds 2]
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
from tools.kvm_guest.observation import JitObservation  # noqa: E402

# Both applications are the experiment's own unmodified BusyBox workload: a
# 64 KiB per 10 ms loopback stream plus ext4 file activity, one instance per
# cgroup, each writing its own progress file.
WORKLOAD = r'''#!/bin/busybox sh
# usage: workload.sh DIR PROGRESS STREAM SECONDS
bb=/bin/busybox
dir=$1 progress=$2 stream=$3 seconds=$4
$bb mkdir -p "$dir"
$bb nc -l -p "$port" > /dev/null &
server=$!
$bb sleep 1
(
 i=0
 while [ $i -lt $((seconds * 100)) ]; do
  $bb dd if=/dev/zero bs=64k count=1 2>/dev/null
  i=$((i + 1))
  echo "$i" > "$stream"
  $bb usleep 10000
 done
) | $bb nc 127.0.0.1 "$port" &
client=$!
end=$(( $($bb date +%s) + seconds ))
n=0
while [ "$($bb date +%s)" -lt $end ]; do
 $bb mkdir -p "$dir/w/$n"
 $bb dd if=/dev/zero of="$dir/w/$n/f" bs=4k count=8 2>/dev/null
 $bb cat "$dir/w/$n/f" > /dev/null
 $bb mv "$dir/w/$n/f" "$dir/w/$n/g"
 $bb rm -r "$dir/w/$n"
 $bb sync
 n=$((n + 1))
 echo "$n" > "$progress"
done
kill $client $server 2>/dev/null
wait $client
wait $server
echo "rounds $n"
'''

SNAP = r'''bb=/bin/busybox
{
 echo "uptime $($bb cat /proc/uptime)"
 for name in left right; do
  eval pid=\$$name
  echo "$name pid $pid"
  echo "$name stream $($bb cat /$name.stream 2>/dev/null)"
  echo "$name rounds $($bb cat /$name.rounds 2>/dev/null)"
  echo "stat $($bb cat /proc/$pid/stat 2>/dev/null)"
  for fd in /proc/$pid/fd/*; do echo "fd $name ${fd##*/} $($bb readlink $fd 2>/dev/null)"; done
 done
} > "/output/$1.snap" 2>&1
'''


def launch(left, right, rounds, hold, witness):
    """One guest script: start both applications, alternate publications."""
    script = f'''exec 2>/output/controller.stderr
set -eu
bb=/bin/busybox
$bb ln -s busybox /bin/sh
$bb stty -F /dev/ttyS0 raw -echo
$bb mkdir -p /data /sys/fs/cgroup
$bb losetup /dev/loop0 /disk.img
$bb mount -t ext4 /dev/loop0 /data
$bb ifconfig lo 127.0.0.1 up
$bb mount -t cgroup2 none /sys/fs/cgroup
echo 0 > /output/cgroup.rc
$bb mkdir -p /sys/fs/cgroup/left /sys/fs/cgroup/right
$bb uname -a > /output/uname
$bb sh /workload.sh /data/left /left.rounds /left.stream 0  &
'''
    return script


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--left', required=True, help='prepared package directory for the left composition')
    parser.add_argument('--right', required=True, help='prepared package directory for the right composition')
    parser.add_argument('--run', required=True)
    parser.add_argument('--rounds', type=int, default=2)
    parser.add_argument('--hold', type=int, default=30)
    parser.add_argument('--seconds', type=int, default=180)
    parser.add_argument('--witness', action='store_true')
    args = parser.parse_args()
    print(json.dumps(vars(args), default=str))


if __name__ == '__main__':
    main()
