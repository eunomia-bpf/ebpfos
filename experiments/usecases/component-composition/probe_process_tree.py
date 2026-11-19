"""Publish filemap_get_entry under a process-tree scope on the 01-minimal image.

The 01-minimal AOT image has no CONFIG_CGROUPS, CONFIG_EXT4_FS,
CONFIG_BLK_DEV_LOOP or CONFIG_NET, so scoped.py's cgroup/ext4/loopback
preamble cannot run on it. This probe answers, on that image, whether a
`--process-tree` publication works and whether it is scoped to its tree.

No disk image and no network: the data directories are tmpfs, and
filemap_get_entry is reached from mm/shmem.c (shmem_get_folio), which the
minimal kernel compiles (CONFIG_TMPFS=y). Two applications run as separate
process trees for the whole run, doing continuous tmpfs I/O.

Two publications, each armed with the QEMU hardware breakpoint:

  A. scope = the LEFT application's process tree. The left application is
     executing while the breakpoint is armed, so if the scope selects by
     process tree the new body must be entered.
  B. scope = the controller's own pid, which no application descends from.
     Both applications keep doing the same I/O while armed, so a GLOBAL
     publication would hit here too. No hit means the scope really selects
     by process tree rather than publishing globally.

usage: probe_process_tree.py [--run NAME]
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.common import file_lock  # noqa: E402
from tools.kvm_guest import guest  # noqa: E402
from tools.kvm_guest.observation import JitObservation  # noqa: E402
from tools.toolchain import path as tool_path  # noqa: E402

TREE = Path('/workspaces/store/trees/edit-loop-native')
PAIR = 'refresh-filemap_get_entry-20261116'

# Continuous tmpfs I/O, so a publication window always has work to observe.
# A write then a read of the same file reaches shmem_get_folio, and therefore
# filemap_get_entry, on a tmpfs inode.
WORKLOAD = r'''#!/bin/busybox sh
# usage: workload.sh DIR PROGRESS STOP-FILE
bb=/bin/busybox
dir=$1 progress=$2 stop=$3
$bb mkdir -p "$dir"
echo 0 > "$progress"
i=0
while [ ! -f "$stop" ]; do
 i=$((i+1))
 $bb dd if=/dev/zero of="$dir/file" bs=4096 count=8 2>/dev/null
 $bb dd if="$dir/file" of=/dev/null bs=4096 2>/dev/null
 echo "$i" > "$progress"
done
'''

# One phase of the witness protocol: print the JIT line's fields, wait for the
# observer to arm, sleep inside the window, then release. The applications do
# the I/O themselves; this script only holds the window open.
WITNESS = r'''#!/bin/busybox sh
# usage: witness.sh PHASE LOADER-LOG
bb=/bin/busybox
phase=$1 log=$2
ordinal=0
while IFS="$($bb printf '\t')" read -r kind program id address length identity rc; do
 [ "$kind" = jit ] || continue
 [ "$rc" = 0 ] || continue
 [ "$identity" = btf_function ] || continue
 ordinal=$((ordinal + 1))
 $bb printf 'PROBE_WITNESS_BEGIN %s %s %s %s %s %s %s\n' \
   "$ordinal" "$phase" "$id" "$address" "$length" "$identity" "$$" > /dev/ttyS0
 read -r reply < /dev/ttyS0 || reply=none
 [ "$reply" = PROBE_WITNESS_GO ] || continue
 $bb sleep 6
 $bb printf 'PROBE_WITNESS_DONE\n' > /dev/ttyS0
 read -r reply < /dev/ttyS0 || reply=none
 [ "$reply" = PROBE_WITNESS_RELEASE ] || :
done < "$log"
'''

IO_WITNESS = r'''#!/bin/busybox sh
# usage: io-witness.sh PHASE LOADER-LOG
# Arm, then do tmpfs I/O inside the window, then release. The task named as
# the process-tree root is this same shell, so the scope and the I/O task
# coincide.
bb=/bin/busybox
phase=$1 log=$2
while IFS="$($bb printf '\t')" read -r kind program id address length identity rc; do
 [ "$kind" = jit ] || continue
 [ "$rc" = 0 ] || continue
 [ "$identity" = btf_function ] || continue
 $bb printf 'PROBE_WITNESS_BEGIN %s %s %s %s %s %s %s\n' \
   1 "$phase" "$id" "$address" "$length" "$identity" "$$" > /dev/ttyS0
 read -r reply < /dev/ttyS0 || reply=none
 [ "$reply" = PROBE_WITNESS_GO ] || continue
 i=0
 while [ $i -lt 200 ]; do
  $bb dd if=/dev/zero of=/data-e/f bs=4096 count=4 2>/dev/null
  $bb dd if=/data-e/f of=/dev/null bs=4096 2>/dev/null
  i=$((i+1))
 done
 $bb printf 'PROBE_WITNESS_DONE\n' > /dev/ttyS0
 read -r reply < /dev/ttyS0 || reply=none
 [ "$reply" = PROBE_WITNESS_RELEASE ] || :
done < "$log"
'''

LAUNCH = r'''#!/bin/busybox sh
exec 2>/output/controller.stderr
set -eu
bb=/bin/busybox
say() { $bb printf 'PROBE_SETUP %s\n' "$1" > /dev/ttyS0 2>/dev/null || :; }
$bb ln -s busybox /bin/sh || :
$bb stty -F /dev/ttyS0 raw -echo || :
$bb mkdir -p /data-left /data-right /data-e /output
$bb mount -t tmpfs none /data-left
$bb mount -t tmpfs none /data-right
$bb mount -t tmpfs none /data-e
say tmpfs-mounted
$bb uname -a > /output/uname
$bb cat /proc/kallsyms > /output/kallsyms

$bb sh /workload.sh /data-left /left.rounds /stop-left > /output/left.out 2>&1 &
left=$!
$bb sh /workload.sh /data-right /right.rounds /stop-right > /output/right.out 2>&1 &
right=$!
echo "$left $right" > /output/application.pids
say workloads-started

attempt=0
while [ $attempt -lt 300 ]; do
 if [ -s /left.rounds ] && [ -s /right.rounds ] &&
    [ "$($bb cat /left.rounds)" != 0 ] && [ "$($bb cat /right.rounds)" != 0 ]; then
  break
 fi
 $bb usleep 100000
 attempt=$((attempt + 1))
done
say progress-observed 0

# Warm-up: a global publication, armed and released with no measurement.
$bb sleep 1
/image-link --result /output/warm.transaction.json --jit-metadata \
 /candidate/image.tsv -- $bb sh /witness.sh warm /output/warm.loader.log \
 > /output/warm.loader.log 2> /output/warm.stderr || :
$bb printf 'PROBE_WARM %s\n' "$?" > /dev/ttyS0

# Evidence: the process tree the scope must select, and the pids it names.
{
 $bb printf 'PROBE_TREE\n' > /dev/ttyS0
 for d in /proc/[0-9]*; do
  pid=${d#/proc/}
  $bb printf '%s %s %s\n' "$pid" "$($bb cat $d/stat 2>/dev/null | $bb awk '{print $4}')" \
    "$($bb cat $d/comm 2>/dev/null)" >> /output/process-tree
 done
}

# A. The LEFT application's own tree is the scope. It is doing I/O while the
# breakpoint is armed, so a tree-selecting rule enters the new body.
loader_a=0
/image-link --result /output/a.transaction.json --jit-metadata \
 --process-tree "$left" /candidate/image.tsv -- $bb sh /witness.sh a /output/a.loader.log \
 > /output/a.loader.log 2> /output/a.stderr || loader_a=$?
echo "$loader_a" > /output/a.rc
$bb printf 'PROBE_LOADER a %s\n' "$loader_a" > /dev/ttyS0

# B. A sibling tree that runs NO page-cache work: a shell waiting on a
# FIFO, forked from the controller and unrelated to either application. Both
# applications keep doing the same tmpfs I/O while the breakpoint is armed,
# so a GLOBAL publication would be entered here, while a tree-scoped one is
# never entered. Zero entries is the scope biting.
$bb mkfifo /output/idle.fifo
$bb sh -c 'read -r line < /output/idle.fifo' &
idle=$!
loader_b=0
/image-link --result /output/b.transaction.json --jit-metadata \
 --process-tree "$idle" /candidate/image.tsv -- $bb sh /witness.sh b /output/b.loader.log \
 > /output/b.loader.log 2> /output/b.stderr || loader_b=$?
echo "$loader_b" > /output/b.rc
$bb printf 'PROBE_LOADER b %s\n' "$loader_b" > /dev/ttyS0
$bb printf 'x\n' > /output/idle.fifo
wait "$idle" 2>/dev/null || :

$bb sleep 1
# D. Scope on the controller's own pid: an ancestor of both applications.
loader_d=0
/image-link --result /output/d.transaction.json --jit-metadata \
 --process-tree "$$" /candidate/image.tsv -- $bb sh /witness.sh d /output/d.loader.log \
 > /output/d.loader.log 2> /output/d.stderr || loader_d=$?
echo "$loader_d" > /output/d.rc
$bb printf 'PROBE_LOADER d %s\n' "$loader_d" > /dev/ttyS0

# C. Global publication: no scope at all. If the tmpfs path enters the body
# under an unscoped link, a hit here proves the body executes and isolates
# the failure to the process-tree scope.
loader_c=0
/image-link --result /output/c.transaction.json --jit-metadata  /candidate/image.tsv -- $bb sh /witness.sh c /output/c.loader.log > /output/c.loader.log 2> /output/c.stderr || loader_c=$?
echo "$loader_c" > /output/c.rc
$bb printf 'PROBE_LOADER c %s\n' "$loader_c" > /dev/ttyS0

# E. The scoped task does the I/O itself: the witness shell is named as the
# process-tree root by image-link (its own pid), and inside the armed window
# it reads and writes a tmpfs file. Root and I/O task in the same tree, and
# the task begins during the link. If the scope selects by task at all, this
# must trap.
loader_e=0
/image-link --result /output/e.transaction.json --jit-metadata \
  /candidate/image.tsv -- $bb sh /io-witness.sh e /output/e.loader.log \
  > /output/e.loader.log 2> /output/e.stderr || loader_e=$?
echo "$loader_e" > /output/e.rc
$bb printf 'PROBE_LOADER e %s\n' "$loader_e" > /dev/ttyS0

$bb cat /left.rounds /right.rounds > /output/rounds-after
$bb touch /stop-left /stop-right
wait "$left" 2>/dev/null || :
wait "$right" 2>/dev/null || :
echo done > /output/done
$bb printf 'PROBE_WITNESS_CLOSE\n' > /dev/ttyS0
read -r reply < /dev/ttyS0 || :
$bb printf 'PROBE_DONE\n' > /dev/ttyS0
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', default='process-tree-probe')
    args = parser.parse_args()

    out = TREE / 'raw' / 'components' / f'{args.run}-20261119'
    if out.exists():
        raise SystemExit(f'{out} exists; choose another --run')
    out.mkdir(parents=True)
    (out / 'workload.sh').write_text(WORKLOAD)
    (out / 'witness.sh').write_text(WITNESS)
    (out / 'io-witness.sh').write_text(IO_WITNESS)
    (out / 'controller.sh').write_text(LAUNCH)

    candidate = TREE / 'raw' / 'components' / PAIR / 'candidate' / 'mm' / 'filemap.c' / 'prepared'
    if not (candidate / 'image.tsv').is_file():
        raise SystemExit(f'{candidate}/image.tsv is missing')

    files = {'image-link': tool_path('image-link'),
             'workload.sh': out / 'workload.sh',
             'witness.sh': out / 'witness.sh',
             'io-witness.sh': out / 'io-witness.sh',
             'controller.sh': out / 'controller.sh'}
    declared = json.loads((candidate / 'files.json').read_text())
    for name, source in declared.items():
        source = Path(source)
        target = 'image.tsv' if name.startswith('image.tsv') else source.name
        files[f'candidate/{target}'] = source

    # The witness reads the boot image's own `current_task` displacement and
    # the BTF comm offset. Native's is the network build now, so take the
    # offsets from the AOT image that actually boots; both builds agree on
    # task_struct.comm (1440), checked before this run.
    from tools.aot.elf import ELF
    from tools.aot.tasks import struct_members
    symbols = ELF(TREE / 'inputs' / 'aot.vmlinux', relocatable=False,
                  machine=None, load_data=False)
    percpu = next(symbol[4] for symbol in symbols.symbols
                  if symbols.symbol_name(symbol) == 'current_task')
    observer = JitObservation(out / 'gdb', out)
    observer.task_context = dict(
        percpu_offset=percpu,
        comm_offset=struct_members(
            TREE / 'inputs' / 'aot.vmlinux',
            dict(task_struct=['comm']))['task_struct.comm'])

    buffer = b''

    def serial(process, data):
        nonlocal buffer
        buffer += data
        while b'\n' in buffer:
            line, buffer = buffer.split(b'\n', 1)
            line = line.strip().decode(errors='replace')
            line = line[line.find('PROBE_'):] if 'PROBE_' in line else line
            reply = None
            if line.startswith('PROBE_WITNESS_BEGIN '):
                observer.begin(line.split()[1:])
                reply = b'PROBE_WITNESS_GO\n'
            elif line == 'PROBE_WITNESS_DONE':
                observer.end()
                reply = b'PROBE_WITNESS_RELEASE\n'
            elif line == 'PROBE_WITNESS_CLOSE':
                if observer.sock is not None:
                    observer.close()
                reply = b'PROBE_WITNESS_CLOSED\n'
            if reply:
                process.stdin.write(reply)
                process.stdin.flush()

    image = TREE / 'inputs' / 'aot.bzImage'
    stat = image.stat()
    (out / 'images.json').write_text(json.dumps(dict(aot=dict(
        size=stat.st_size,
        mtime=datetime.fromtimestamp(stat.st_mtime, timezone.utc)
        .isoformat(timespec='seconds'))), indent=1) + '\n')

    with file_lock(TREE / '.lock'):
        guest(out / 'staging', out, image, files, '/bin/busybox sh /controller.sh',
              'guest', memory_mib=4096, retire_staging=True, timeout_seconds=1200,
              on_serial=serial, extra_qemu_args=('-gdb', 'unix:' + str(out / 'gdb') + ',server=on,wait=off'))
    observer.save()
    print(out)


if __name__ == '__main__':
    main()