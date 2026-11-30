"""Two continuing applications, each with its own component version, in one boot.

Both applications are the experiment's unmodified BusyBox workload, each in
its own cgroup and each writing its own progress counters. One component has
two compiled versions (pair.py): the image's own body and a behaviourally
different body from a neighbouring release. Each round publishes one version
into one cgroup through the existing kernel-rule path (`image-link --cgroup`)
and rolls it back by detaching, so:

- one cgroup runs the changed implementation while the other keeps the
  image's, which is the per-process composition the experiment asks for;
- the publication is scoped to a cgroup, so the untouched application is the
  control that the change did not become global;
- both applications run throughout, so continuity is observed rather than
  assumed.

With --witness the QEMU hardware breakpoint records, per phase, which
version's JIT code executed and which task was running.

usage: scoped.py --tree T --pair DIR/pair.json --run NAME [--rounds 2]
"""
import argparse
import fcntl
import csv
import gzip
import json
import re
import statistics
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402
from tools.common import file_lock, write_csv  # noqa: E402
from tools.kvm_guest.observation import JitObservation  # noqa: E402
from tools.toolchain import path as tool_path  # noqa: E402

WORKLOAD = r'''#!/bin/busybox sh
# The unmodified application: BusyBox file activity on the ext4 disk and one
# loopback TCP stream between two BusyBox nc, fed 64 KiB every 10 ms.
# usage: workload.sh DIR PROGRESS STREAM PORT STOP-FILE
# Runs until STOP-FILE exists. The progress and stream counters are written
# from the first instant, so the controller never waits on an empty file.
bb=/bin/busybox
dir=$1 progress=$2 stream=$3 port=$4 stop=$5
$bb mkdir -p "$dir"
echo 0 > "$progress"
echo 0 > "$stream"
(
 while [ ! -f "$stop" ]; do $bb sleep 1; done
) | $bb nc -l -p "$port" > /dev/null &
server=$!
$bb sleep 1
(
 i=0
 while [ ! -f "$stop" ]; do
  $bb dd if=/dev/zero bs=64k count=1 2>/dev/null
  i=$((i + 1))
  echo "$i" > "$stream"
  $bb usleep 10000
 done
) | $bb nc 127.0.0.1 "$port" &
client=$!
# The TCP-ioctl client: tcp_ioctl serves SIOCINQ/SIOCOUTQ/SIOCOUTQNSD, which
# nothing else in this workload issues, so a version published for that
# function would be bound and never executed. It asks a real TCP socket.
(
 while [ ! -f "$stop" ]; do /tcp-inq 127.0.0.1 "$port" 200 > /dev/null 2>&1; done
) &
inq=$!
# A fresh connect to a server OUTSIDE both application scopes, issued from this
# process's own cgroup: the connect and its handshake are what a version of
# the connect path serves, and the peer is in neither scope. One new socket
# per iteration, as KOPS asked (2026-11-13), rather than reusing this
# application's own connection.
(
 while [ ! -f "$stop" ]; do /tcp-inq 127.0.0.1 5002 1 > /dev/null 2>&1; done
) &
neither=$!
echo "$$ $server $client $inq $neither" > "$progress.pids"
n=0
while [ ! -f "$stop" ]; do
 $bb mkdir -p "$dir/w/$n"
 $bb dd if=/dev/zero of="$dir/w/$n/f" bs=4k count=8 2>/dev/null
 $bb cat "$dir/w/$n/f" > /dev/null
 $bb mv "$dir/w/$n/f" "$dir/w/$n/g"
 $bb ln -s g "$dir/w/$n/s"
 $bb stat "$dir/w/$n/s" > /dev/null
 $bb ls -l "$dir/w/$n" > /dev/null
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

START = r'''#!/bin/busybox sh
# usage: start.sh CGROUP COMMAND ARGS...
# Put this process in its cgroup, then become the application. The
# application's own children inherit the group.
bb=/bin/busybox
group=$1
shift
echo $$ > "$group/cgroup.procs" || :
exec "$@"
'''


SNAP = r'''bb=/bin/busybox
# The caller names the snapshot; keep it before reading the PIDs, because
# 'set --' replaces the positional parameters.
name=$1
pids=$($bb cat /output/application.pids 2>/dev/null)
left=${pids%% *}
right=${pids##* }
{
 echo "uptime $($bb cat /proc/uptime)"
 for name in left right; do
  eval pid=\$$name
  echo "$name pid $pid"
  echo "$name stream $($bb cat /"$name".stream 2>/dev/null)"
  echo "$name rounds $($bb cat /"$name".rounds 2>/dev/null)"
  echo "stat $($bb cat /proc/"$pid"/stat 2>/dev/null)"
  for fd in /proc/"$pid"/fd/*; do echo "fd $name ${fd##*/} $($bb readlink "$fd" 2>/dev/null)"; done
 done
} > "/output/$name.snap" 2>&1
'''



def current_task_offset(tree, image='aot'):
    """The selected image's GS displacement for `current_task`.

    GS holds a relocation delta from the linked per-CPU symbols. A relative
    layout offset omits __per_cpu_start when that section has a nonzero VMA.
    Native and AOT link placements can differ, so use the actual boot image.
    """
    from tools.aot.elf import ELF
    symbols = ELF(tree/'inputs'/(image+'.vmlinux'), relocatable=False,
                  machine=None, load_data=False)
    return next(symbol[4] for symbol in symbols.symbols
                if symbols.symbol_name(symbol) == 'current_task')


def round_phases(index, components, combined):
    """The phases one round runs, in order: plain, then each side."""
    if combined:
        return [f'left-all-{index}', f'right-all-{index}']
    return [f'{side}-c{component}-{index}'
            for component in range(components) for side in ('left', 'right')]


def launch(rounds, hold, witness, components, combined=False, sides=('left', 'right'),
           verified_only=False, switch_markers=False):
    """Start both applications, then alternate scoped publications.

    Every step before the first publication writes a marker to the serial
    console, so a guest that stops early says where. Each application runs
    until its own stop file, and the wait for its first counter is bounded.
    """
    script = r'''exec 2>/output/controller.stderr
set -eu
bb=/bin/busybox
say() { $bb printf 'COMPOSE_SETUP %s\n' "$1" > /dev/ttyS0 2>/dev/null || :; }
$bb ln -s busybox /bin/sh || :
$bb stty -F /dev/ttyS0 raw -echo || :
$bb mkdir -p /data /sys/fs/cgroup /output
say mounted-root
$bb losetup /dev/loop0 /disk.img
$bb mount -t ext4 /dev/loop0 /data
say disk-mounted
$bb ifconfig lo 127.0.0.1 up
say loopback-up
if $bb mount -t cgroup2 none /sys/fs/cgroup 2> /output/cgroup.stderr; then
 echo 0 > /output/cgroup.rc
else
 echo 1 > /output/cgroup.rc
fi
say cgroup-$($bb cat /output/cgroup.rc)
$bb mkdir -p /sys/fs/cgroup/left /sys/fs/cgroup/right
# A neutral listener in the controller's own cgroup (the root scope), outside
# both application scopes: each application opens a fresh connection to it from
# inside its own cgroup, so the connect runs under that scope's composition
# while the peer belongs to neither (KOPS, 2026-11-13: a client talking only
# to its own peer may never reach the connect path being specialised).
# -ll, not -l: plain -l exits after one connection, so the port would be
# unbound between iterations and connects from the applications would fail
# (busybox nc documents -ll as the persistent server form).
$bb sh -c 'while [ ! -f /stop-neither ]; do $bb nc -ll -p 5002 > /dev/null; done' &
say neutral-listener
$bb uname -a > /output/uname
$bb cat /proc/kallsyms > /output/kallsyms
$bb sh /start.sh /sys/fs/cgroup/left /bin/busybox sh /workload.sh /data/left \
 /left.rounds /left.stream 5000 /stop-left > /output/left.out 2> /output/left.err &
left=$!
$bb sh /start.sh /sys/fs/cgroup/right /bin/busybox sh /workload.sh /data/right \
 /right.rounds /right.stream 5001 /stop-right > /output/right.out 2> /output/right.err &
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
echo "$attempt" > /output/startup-ticks
say progressing-$($bb cat /left.rounds)-$($bb cat /right.rounds)
for side in changed image; do
 : > "/$side/image.tsv"
 for index in 0 1 2 3; do
  [ -f "/$side/$index/image.tsv" ] || continue
  $bb sed "s|^|$index/|" "/$side/$index/image.tsv" >> "/$side/image.tsv"
 done
done
say packages-merged
$bb sh /snap.sh both-before
set +e
'''
    if switch_markers:
        script += '$bb cat /proc/meminfo > /output/m10-meminfo-0\n'
    phase_number=0
    for index in range(rounds):
        # The same application over the same window with no publication: the
        # one-composition control each composed window is paired against.
        # The pause probe runs here too, with no publication: the same
        # window, the same cgroup, no switch. Without this baseline the
        # published window's maximum gap cannot be attributed to the switch.
        script += (f'$bb sh -c "echo \\$\\$ > /sys/fs/cgroup/{sides[0]}/cgroup.procs; '
                   f'/compose-state pause 4" > /output/state-pause-plain-{index} 2>&1 &\n'
                   f'$bb sh /w.sh plain-{index} {hold} 0 {64 + index}\n'
                   f'echo $? > /output/plain-{index}.rc\n'
                   f'$bb printf "COMPOSE_PHASE plain-%s\\n" {index} > /dev/ttyS0\n')
        # Left runs the changed bodies, right the image's own bodies, each
        # published into its own cgroup: the same components as two different
        # implementations in one boot. Each component is its own transaction,
        # so a body the verifier refuses is reported alone instead of
        # suppressing the components that load; --combined makes one
        # transaction per side with refused objects kept native.
        groups = ([(None, f'{sides[0]}-all-{index}', f'{sides[1]}-all-{index}')]
                  if combined else
                  [(component, f'left-c{component}-{index}', f'right-c{component}-{index}')
                   for component in range(components)])
        for group_index, (component, left_phase, right_phase) in enumerate(groups):
            for side_slot, (side, folder, phase) in enumerate(
                    (('left', 'changed', left_phase),
                     ('right', 'image', right_phase))):
                # A distinct loop index per phase: an index that already
                # exists answers -EEXIST from loop_add's own idr_alloc, so
                # each phase gets its own and a phase is never served by an
                # earlier phase's device.
                slot = 2 * (index * len(groups) + group_index) + side_slot
                plan = (f'/{folder}/image.tsv' if combined
                        else f'/{folder}/{component}/image.tsv')
                keep = '--keep-native ' if combined else ''
                # Case study 2: the agent's scope accepts only verified
                # versions, so the changed side's publication refuses a body
                # the verifier rejected instead of retrying it trusted. The
                # image's own side keeps the loader's default: those bodies
                # are the image's, not a user's submission.
                if verified_only and side == 'left':
                    keep += '--verified-only '
                # Deferred work outstanding across the switch, of two kinds:
                # an AIO write and a one-shot POSIX timer are both queued
                # before the link and collected after it. The probe reports
                # the kernel's own completion (`res`) and whether the timer
                # wheel fired, so neither depends on timestamps.
                script += (f'/compose-state defer /output/deferred-{phase} 3 '
                           f'> /output/state-defer-{phase} 2>&1 &\n')
                # The application-side pause: a getpid(2) loop in this
                # cgroup runs from just before the link until the loader
                # has finished, so its longest gap is the switch as the
                # application itself felt it.
                # `$$` is the shell that execs the probe, so the pid written
                # into cgroup.procs is the probe's own after the exec.
                script += (f'$bb sh -c "echo \\$\\$ > /sys/fs/cgroup/{side}/cgroup.procs; '
                           f'/compose-state pause 4" > /output/state-pause-{phase} 2>&1 &\n')
                # The loader's own status is what a phase published under, and
                # a verified-only phase may exit with the verifier's errno when
                # the version it was offered was refused (scoped.py's answer
                # for that phase). `set -e` would otherwise end the controller
                # here and the phases after it would never run, so the status
                # is captured and the script continues.
                phase_number += 1
                if switch_markers:
                    script += f'$bb printf \"CS2_SWITCH update_begin {phase_number} m10\\n\" > /dev/console\n'
                script += (f'/compose-state switch before > /output/switch-before-{phase} 2>&1 || :\n'
                           f'loader_rc=0\n'
                           f'/image-link --result /output/{phase}.transaction.json '
                           f'--jit-metadata {keep}--cgroup /sys/fs/cgroup/{side} '
                           f'{plan} -- $bb sh /w.sh {phase} '
                           f'{hold} {int(witness)} {slot} > /output/{phase}.loader.log '
                           f'2> /output/{phase}.loader.stderr || loader_rc=$?\n'
                           f'echo $loader_rc > /output/{phase}.rc\n'
                           f'/compose-state switch after > /output/switch-after-{phase} 2>&1 || :\n'
                           f'$bb printf "COMPOSE_PHASE %s\\n" {phase} > /dev/ttyS0\n'
                           f'$bb sh /snap.sh published-{phase}\n'
                           f'$bb printf "COMPOSE_LOADER %s %s\\n" {phase} '
                           f'"$($bb cat /output/{phase}.rc)" > /dev/ttyS0\n'
                           f'$bb sh /snap.sh rollback-{phase}\n'
                   f'ids=$($bb sed -n "s/^jit\\t[^\\t]*\\t\\([0-9]*\\)\\t.*/\\1/p" '
                   f'/output/{phase}.loader.log | $bb sort -u | $bb tr "\\n" " ")\n'
                   f'$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-{phase} 2>&1 || :\n')
                if switch_markers:
                    script += f'$bb printf \"CS2_SWITCH update_end {phase_number} m10\\n\" > /dev/console\n'
                    if phase_number%10==0:
                        script += f'$bb cat /proc/meminfo > /output/m10-meminfo-{phase_number}\n'
                    if phase_number%10==0:
                        script += f'$bb cat /proc/meminfo > /output/m10-meminfo-{phase_number}\n'
    if witness:
        script += r'''$bb printf 'COMPOSE_WITNESS_CLOSE\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
'''
    script += r'''$bb sh /snap.sh both-after
$bb touch /stop-left /stop-right /stop-neither
wait "$left"
echo $? > /output/left.rc
wait "$right"
echo $? > /output/right.rc
$bb umount /data
$bb losetup -d /dev/loop0
say done
'''
    return script


WITNESS = r'''set -eu
phase=$1 hold=$2 witness=$3 slot=${4:-0}
bb=/bin/busybox
# The application runs inside the published window; a snapshot taken here is
# the only one that observes work done while the version is live.
$bb sh /snap.sh held-start-$phase
if [ "$witness" = 1 ] && [ -s "/output/$phase.loader.log" ]; then
 ordinal=0
 while IFS="$($bb printf '\t')" read -r kind program id address length identity rc; do
  [ "$kind" = jit ] || continue
  [ "$rc" = 0 ] || continue
  [ "$identity" = btf_function ] || continue
  ordinal=$((ordinal + 1))
  $bb printf 'COMPOSE_WITNESS_BEGIN %s %s %s %s %s %s %s\n' "$ordinal" "$phase" "$id" "$address" "$length" "$identity" "$$" > /dev/ttyS0
  read -r reply < /dev/ttyS0 || reply=none
  [ "$reply" = COMPOSE_WITNESS_GO ] || continue
  $bb sleep 1
  # The driver's component has no steady-state load of its own: nothing the
  # application does calls it, so the probe's call must happen while the
  # breakpoint is armed. Issuing it before DONE is what puts it inside the
  # window; after DONE the observer has disarmed (2026-11-13).
  # Each phase asks for its own index: an index already created answers
  # -EEXIST from loop_add's idr_alloc, which would show the body ran without
  # allocating anything.
  # Only for the loop driver's own row: the helper allocates, so a second
  # call in the same phase would be answered -EEXIST and the file would keep
  # that answer instead of the allocating one. `loop_add` is the row whose
  # program is the driver's.
  if [ "$program" = loop_add ]; then
    /loop-ctl64 "$((64 + slot))" > /output/state-loop64-$phase 2>&1
    echo "rc=$?" >> /output/state-loop64-$phase
  fi
  $bb printf 'COMPOSE_WITNESS_DONE\n' > /dev/ttyS0
  read -r reply < /dev/ttyS0 || reply=none
  [ "$reply" = COMPOSE_WITNESS_RELEASE ] || :
 done < "/output/$phase.loader.log"
fi
$bb sleep 2
$bb sh -c '/compose-state block' > /output/state-block-$phase 2>&1 || :
# The driver component's own call, inside the held window: LOOP_CTL_ADD on
# /dev/loop-control -> loop_control_ioctl -> loop_add(parm), a direct,
# unconditional call on the 64-bit path this kernel can exec. The 32-bit route
# through lo_ioctl is closed twice over: the kernel has no IA32 emulation
# (job 702) and the 64-bit route arrives through a block_device_operations
# table entry the publication does not rewrite.
$bb sh -c '/compose-state pass /shared.dat' > /output/state-pass-$phase 2>&1 || :
$bb sh -c '/compose-state split /shared.dat /sys/fs/cgroup/right/cgroup.procs' \
 > /output/state-split-$phase 2>&1 || :
$bb sleep "$hold"
$bb sh /snap.sh held-end-$phase
echo "$hold" > "/output/$phase.window"
'''


def snapshot(text):
    result = dict(stats={}, fds={}, stream={}, rounds={}, uptime=None, pids={})
    for line in text.splitlines():
        kind, _, rest = line.partition(' ')
        if kind == 'stat' and ') ' in rest:
            pid = int(rest.split(' ', 1)[0])
            fields = rest.rsplit(') ', 1)[1].split()
            result['stats'][pid] = dict(state=fields[0], start_ticks=int(fields[19]))
        elif kind == 'fd':
            side, fd, target = rest.split(' ', 2)
            result['fds'][f'{side}/{fd}'] = target
        elif kind in ('left', 'right'):
            field, _, value = rest.partition(' ')
            if field in ('stream', 'rounds') and value.strip().isdigit():
                result[field][kind] = int(value)
            elif field == 'pid' and value.strip().isdigit():
                result['pids'][kind] = int(value)
        elif kind == 'uptime':
            result['uptime'] = float(rest.split()[0])
    return result


def grabbed(pattern, text, flags=0):
    """The first group of `pattern` in `text`, or None.

    The older entries here wrote `(re.search(p, t) or [None, None])[1]`, which
    indexes the Match object rather than its group when the search succeeds, so
    they returned a character of the match (a digit, by luck) instead of the
    group, and raised IndexError on anything else.
    """
    found = re.search(pattern, text or '', flags)
    return found.group(1) if found else None


def analyze(out, rounds, pair, components, combined=False):
    """Read the guest's own records: continuity, publication, execution."""
    def read(name):
        path = out/'guest'/(name+'.gz')
        return gzip.decompress(path.read_bytes()).decode(errors='replace') if path.is_file() else None
    phases = ['both-before']
    for index in range(rounds):
        phases += [f'held-start-plain-{index}', f'held-end-plain-{index}']
        for phase in round_phases(index, len(components), combined):
            phases += [f'held-start-{phase}', f'held-end-{phase}',
                       f'published-{phase}', f'rollback-{phase}']
    phases.append('both-after')
    snaps = {phase: snapshot(read(phase+'.snap') or '') for phase in phases}
    first = snaps['both-before']
    rows = []
    for index in range(rounds):
        for phase in round_phases(index, len(components), combined):
            side = phase.split('-', 1)[0]
            item = (dict(holder=';'.join(component.get('holder', '')
                                         for component in components))
                    if combined else components[int(phase.split('-c')[1].split('-')[0])])
            transaction = json.loads(read(phase+'.transaction.json') or '{}')
            published, after = snaps[f'published-{phase}'], snaps[f'rollback-{phase}']
            held = (snaps[f'held-start-{phase}'], snaps[f'held-end-{phase}'])
            # A continuing application keeps its PIDs and start times, and its
            # progress counters advance across a publication. Two empty
            # dictionaries compare equal, so a phase whose snapshot never
            # arrived - a boot that panicked, for one - would otherwise report
            # continuity that was never observed; the baseline must hold at
            # least one process, and so must each phase compared against it.
            baseline = {pid: stat['start_ticks'] for pid, stat in first['stats'].items()}
            staying = bool(baseline) and all(
                {pid: stat['start_ticks'] for pid, stat in snap['stats'].items()}
                == baseline and snap['stats']
                for snap in (published, after))
            rows.append(dict(
                phase=phase, cgroup=side, component=item.get('holder', ''),
                loader_rc=(read(phase+'.rc') or '').strip(),
                publication_attempted=transaction.get('publication_attempted'),
                publication_error=transaction.get('publication_error'),
                restoration_error=transaction.get('restoration_error'),
                linked_entries=transaction.get('linked_entries'),
                restored_entries=transaction.get('restored_entries'),
                # The scope's own verdict for the version it was offered: the
                # receipt's refused count (a verified-only publication keeps a
                # refused body out of its scope) and the verifier's errno. A
                # function's copies are its image and changed bodies, so the
                # errno is read from whichever copy carries it.
                refused=transaction.get('refused'),
                refusal_error=(next((copy.get('load', {}).get('refusal_error')
                                     for function in transaction.get('functions', [])
                                     for copy in function.get('copies', [])
                                     if copy.get('load', {}).get('refusal_error') is not None),
                                    None)),
                same_processes=staying,
                left_rounds=dict(before=published['rounds'].get('left'),
                                 after=after['rounds'].get('left')),
                right_rounds=dict(before=published['rounds'].get('right'),
                                  after=after['rounds'].get('right')),
                # Work completed while the version was live, per side, against
                # the same window with no publication.
                held=dict(seconds=int((read(phase+'.window') or '0').strip() or 0),
                          left=dict(start=held[0]['rounds'].get('left'),
                                    end=held[1]['rounds'].get('left')),
                          right=dict(start=held[0]['rounds'].get('right'),
                                     end=held[1]['rounds'].get('right')))))
    witness = json.loads((out/'witness.json').read_text()) if (out/'witness.json').is_file() else []
    by_phase = {}
    for row in witness:
        by_phase.setdefault(row.get('composition_phase'), []).append(row)
    for row in rows:
        hits = by_phase.get(row['phase'], [])
        row['methods_observed'] = len(hits)
        row['methods_executed'] = sum(bool(hit.get('hardware_hit')) for hit in hits)
        row['other_task_executions'] = sum(bool(hit.get('hardware_hit')) and
                                          hit.get('task_matches_application') is False for hit in hits)
        # The witness must show the published program executing in the
        # application, not merely that it loaded.
        row['execution_observed'] = bool(row['methods_executed'])
    # Which version each cgroup actually published: the transaction's own
    # per-function receipt carries the loaded program id, so the two sides'
    # versions are compared by identity, not inferred from package paths.
    # Switching pauses and post-detach references come from the loader's own
    # optional observation mode: control-operation durations and, after all
    # its descriptors close, one program-id lookup per unique loaded id.
    pauses, lookups = {}, {}
    for row in rows:
        control, references = {}, []
        for line in (read(row['phase']+'.loader.log') or '').splitlines():
            fields = line.split('\t')
            if fields[0] == 'control_ns' and len(fields) == 3:
                control.setdefault(fields[1], []).append(int(fields[2]))
            elif fields[0] == 'program_id_lookup' and len(fields) == 3:
                references.append(dict(program_id=int(fields[1]), query_rc=int(fields[2])))
        pauses[row['phase']] = control
        lookups[row['phase']] = references
        # The delayed probe waits outside every loader reference, so its
        # answer distinguishes a live reference from a released id.
        # The guest's own query after the wait: a released id is absent.
        reclaim_text = read('reclaim-'+row['phase']) or ''
        for line in reclaim_text.splitlines():
            match = re.search(r'reclaim program (\d+) present (\d+) errno (\d+) after (\d+) s',
                              line)
            if match:
                references.append(dict(program_id=int(match.group(1)),
                                       present=match.group(2) == '1',
                                       errno=int(match.group(3)),
                                       waited_s=int(match.group(4)), delayed=True))
        # The memory side of the same retirement: the BPF and module areas
        # the probe saw before the grace period, and how many bytes were gone
        # after it and the deferred free.
        before = re.search(r'reclaim vmalloc_before (\d+)', reclaim_text)
        # The guest prints both figures on one line:
        #   reclaim vmalloc_after N vmalloc_returned M
        returned = re.search(r'vmalloc_after (\d+) vmalloc_returned (-?\d+)', reclaim_text)
        if before:
            references.append(dict(vmalloc_before=int(before.group(1)),
                                   vmalloc_after=(int(returned.group(1))
                                                  if returned else None),
                                   vmalloc_returned=(int(returned.group(2))
                                                     if returned else None),
                                   delayed=True))
    versions = {}
    for row in rows:
        transaction = json.loads(read(row['phase']+'.transaction.json') or '{}')
        receipts = []
        for function in transaction.get('functions', []):
            for copy in function.get('copies', []):
                load = copy.get('load') or {}
                # The transaction records a copy's publication under its load
                # receipt; a copy-level key is accepted too, since the writer
                # has used both shapes.
                publication = (copy.get('publication')
                               or load.get('publication') or {})
                receipts.append(dict(function=function.get('function'),
                                      program=load.get('program'),
                                      program_id=load.get('program_id'),
                                      target=load.get('target'),
                                      published=bool(publication,
                                                     ) if isinstance(publication, dict) else None,
                                      publication=publication))
        versions[row['phase']] = receipts
    published_ids = {side: {receipt['function']: receipt['program_id']
                            for phase, receipts in versions.items()
                            for receipt in receipts if phase.startswith(side)}
                     for side in ('left', 'right')}
    differ = sorted(name for name in published_ids['left']
                    if name in published_ids['right'] and
                    published_ids['left'][name] != published_ids['right'][name])
    result = dict(image='inputs/aot.bzImage',
                  pair=pair.get('holder') or ';'.join(
                      component['holder'] for component in pair.get('components', [])),
                  published=versions, versions_differ=differ,
                  switching_pause_ns=pauses, post_detach_lookups=lookups,
                  versions={component['holder']: [version['release']
                                                  for version in component['versions']]
                            for component in components},
                  launch_rc=(read('launch.rc') or '').strip(),
                  cgroup_mount_rc=(read('cgroup.rc') or '').strip(),
                  left_rc=(read('left.rc') or '').strip(), right_rc=(read('right.rc') or '').strip(),
                  left_stdout=read('left.out'), right_stdout=read('right.out'),
                  left_stderr=read('left.err'), right_stderr=read('right.err'),
                  controller_stderr=(read('controller.stderr') or '')[-4000:],
                  processes=first['pids'], sockets_live=sum('socket:' in value for value in
                                                            first['fds'].values()),
                  stream=dict(before=first['stream'], after=snaps['both-after']['stream']),
                  rounds_counters=dict(before=first['rounds'], after=snaps['both-after']['rounds']),
                  phases=rows)
    def window(snaps_):
        start, end = snaps_
        return {side: (end['rounds'].get(side) or 0) - (start['rounds'].get(side) or 0)
                for side in ('left', 'right')}
    plain = [window((snaps[f'held-start-plain-{index}'], snaps[f'held-end-plain-{index}']))
             for index in range(rounds)]
    composed = {}
    for row in rows:
        start, end = row['held']['left'], row['held']['right']
        composed[row['phase']] = dict(
            left=(start['end'] or 0) - (start['start'] or 0),
            right=(end['end'] or 0) - (end['start'] or 0))
    seconds = sorted({row['held']['seconds'] for row in rows if row['held']['seconds']})
    # The two remaining observations, read from the guest's own output: a
    # descriptor carried between processes, and a read outstanding across the
    # switch. A phase with no file simply has no observation.
    state = {}
    for row in rows:
        block = read('state-block-' + row['phase']) or ''
        passed = read('state-pass-' + row['phase']) or ''
        state[row['phase']] = dict(
            blocked=dict(waited_ns=grabbed(r'waited_ns (\d+)', block),
                         returned='block read 1 byte' in block,
                         # The read's own interval, on the guest's clock: an
                         # operation in flight across the publication is an
                         # interval that contains it.
                         entered_ns=grabbed(r'entered_ns (\d+)', block),
                         returned_ns=grabbed(r'returned_ns (\d+)', block),
                         steps=re.findall(r'step (\S+)', block)),
            # Deferred work of two kinds, both queued before the link: the
            # AIO write's own completion, and whether the timer wheel fired
            # the POSIX timer. Neither reads a timestamp.
            # The switch boundary in the probe's own clock, so a deferred item
            # can be ordered against it rather than only reported complete.
            # grabbed(), not `(re.search(...) or [None, None])[1]`: a Match
            # object indexed with [1] yields its second character, which for a
            # digit group is a digit and for anything else raised IndexError
            # (found 2026-11-13 when a switch record finally existed).
            switch=dict(
                before=grabbed(r'step before (\d+)', read('switch-before-' + row['phase'])),
                after=grabbed(r'step after (\d+)', read('switch-after-' + row['phase'])),
                queued=grabbed(r'step defer-submitted (\d+)',
                               read('state-defer-' + row['phase'])),
                completion=grabbed(r'defer events \d+ res -?\d+ res2 -?\d+ waited_ns (\d+)',
                                   read('state-defer-' + row['phase'])),
                # The loader's own instants for the publication and the
                # detach, so an operation's interval can be laid over the
                # switch inside the record (M10's temporal version
                # consistency). A loader log carries these only with
                # --jit-metadata, which every scoped.py phase passes.
                published=grabbed(r'^control_at_ns\tpublish\t(\d+)\t\d+',
                                  read(row['phase'] + '.loader.log'), re.M),
                published_end=grabbed(r'^control_at_ns\tpublish\t\d+\t(\d+)',
                                      read(row['phase'] + '.loader.log'), re.M),
                detached=grabbed(r'^control_at_ns\tdetach\t(\d+)\t\d+',
                                 read(row['phase'] + '.loader.log'), re.M),
                detached_end=grabbed(r'^control_at_ns\tdetach\t\d+\t(\d+)',
                                     read(row['phase'] + '.loader.log'), re.M)),
            deferred=dict((lambda text: dict(
                submitted='defer-submitted' in text,
                events=grabbed(r'defer events (\d+)', text),
                # The probe prints one line, "defer events E res R res2 R2";
                # the AIO result follows " res ", not "defer res ", so the
                # earlier pattern matched nothing and the judge read no
                # completion at all (2026-11-13).
                result=grabbed(r'^defer events \d+ res (-?\d+)', text, re.M),
                timer_armed=grabbed(r'defer timer_armed (\d+)', text),
                timer_fired=grabbed(r'defer timer_fired (\d+)', text),
                fallback='defer fallback pwrite' in text))(read('state-defer-' + row['phase']) or '')),
            # The application-side pause: the getpid(2) loop's own longest
            # gap across the switch, with the distribution beside it.
            pause=dict((lambda text: dict(
                samples=grabbed(r'pause samples (\d+)', text),
                max_ns=grabbed(r'max_ns (\d+)', text),
                mean_ns=grabbed(r'mean_ns (\d+)', text),
                over_1ms=grabbed(r'over_1ms (\d+)', text),
                looped='pause-loop-end' in text))(read('state-pause-' + row['phase']) or '')),
            # The same probe with no publication in that window: the switch's
            # own contribution is the published figure against this one.
            pause_baseline=dict((lambda text: dict(
                samples=grabbed(r'pause samples (\d+)', text),
                max_ns=grabbed(r'max_ns (\d+)', text),
                over_1ms=grabbed(r'over_1ms (\d+)', text),
                looped='pause-loop-end' in text))(
                    read('state-pause-plain-' + row['phase'].split('-')[-1]) or '')),
            # The loop-control ioctl, the 64-bit path into loop_add: its exit
            # status is the driver's own answer, so a reader can tell
            # "reached the driver" from "the helper failed".
            loop32=dict(
                ran=(read('state-loop64-' + row['phase']) is not None),
                text=(read('state-loop64-' + row['phase']) or '').strip().replace(chr(10), ' ')[:80]),
            split=dict(
                joined='child-joined' in (read('state-split-' + row['phase']) or ''),
                received='child-received' in (read('state-split-' + row['phase']) or ''),
                child_read='split child read 1 byte' in (read('state-split-' + row['phase']) or ''),
                parent_reads=len(re.findall(r'split parent (?:read|re-read) 1 byte',
                                            read('state-split-' + row['phase']) or '')),
                status=grabbed(r'split receiver status (\d+)', read('state-split-' + row['phase']) or '')),
            descriptor=dict(
                sent='descriptor-sent' in passed,
                received='received-descriptor' in passed,
                child_read=bool(re.search(r'pass child read 1 byte', passed)),
                parent_reads=len(re.findall(r'pass parent (?:before|after) 1 byte', passed)),
                receiver_status=(re.search(r'pass receiver status (\d+)', passed) or
                                 [None, None])[1],
                steps=re.findall(r'step (\S+)', passed)))
    result['state'] = state
    result['windows'] = dict(plain=plain, composed=composed, seconds=seconds,
                             published=[row['phase'] for row in rows
                                        if (row['linked_entries'] or 0) > 0])
    # The deferred probe's own outcome goes into each phase's row, so a
    # criterion that asks whether deferred work completed across the switch
    # reads the kernel's completion rather than a witness flag: all 18 phases
    # of agent-net6-20261113 completed their AIO write and fired their timer
    # while the judge recorded 15 of 18 (2026-11-13).
    for row in rows:
        each = state.get(row['phase'], {})
        # The cross-application step: the parent opens and reads the file in
        # one cgroup, sends the descriptor over SCM_RIGHTS, and the child joins
        # the OTHER cgroup before reading it, so the reading task's own
        # composition selects the body that serves the read.
        shared = each.get('split') or {}
        loop32 = each.get('loop32') or {}
        row['loop32_ran'] = loop32.get('ran')
        row['loop32_result'] = loop32.get('text')
        row['shared_object_child_joined'] = shared.get('joined')
        row['shared_object_descriptor_received'] = shared.get('received')
        row['shared_object_read_across_cgroups'] = shared.get('child_read')
        row['shared_object_parent_reads'] = shared.get('parent_reads')
        row['shared_object_receiver_status'] = shared.get('status')
        deferral = each.get('deferred') or {}
        row['deferred_events'] = deferral.get('events')
        row['deferred_result'] = deferral.get('result')
        row['deferred_timer_armed'] = deferral.get('timer_armed')
        row['deferred_timer_fired'] = deferral.get('timer_fired')
        crossing = each.get('switch') or {}
        row['switch_before_ns'] = crossing.get('before')
        row['switch_after_ns'] = crossing.get('after')
        row['deferred_queued_ns'] = crossing.get('queued')
        # Queued before the switch and completed after it: the ordering the
        # claim needs, not merely a completion. This test only compares the
        # submit time against the window's close, and the window is ~31 s
        # while the deferral is 3 s, so it passes whether or not the work
        # finished before the window did (CORE, 2026-11-17). The completion
        # claim is carried by the loader's own `control_ns publish`
        # (7.5-11.2 ms) against `queued + 3 s`, which leaves >= 2.99 s in
        # every phase of 1434.
        def _num(name):
            value = crossing.get(name)
            return int(value) if value and str(value).isdigit() else None
        queued, after = _num('queued'), _num('after')
        row['deferred_crossed_switch'] = (queued is not None and after is not None and queued < after)
        row['deferred_completed'] = (deferral.get('events') == '1' and
                                     deferral.get('result') == '1' and
                                     deferral.get('timer_fired') == '1')
        # M10's temporal version consistency (operator, 2026-10-28): every
        # logical operation runs wholly in one version configuration. The
        # deferred_crossed_switch column above only orders a queue time
        # before the window's close, which a 31 s window against a 3 s
        # deferral satisfies regardless. This is the deciding check: an
        # operation that was in flight when the publication happened, and
        # the version the witness recorded for it. The publication's own
        # instants come from the loader's `control_at_ns publish` line, the
        # operation's interval from the probe's own entry and exit stamps,
        # both on the guest's CLOCK_MONOTONIC.
        published = _num('published')
        detached = _num('detached')
        # Every operation the phase's probe stamped, each as its own
        # [entry, exit] on the guest's CLOCK_MONOTONIC: the blocked read, the
        # one-shot timer (armed before the loader runs, disarmed by the wheel
        # 3 s later), and the AIO write (submitted before the loader too,
        # completing within milliseconds). The check then asks which of them
        # brackets the publication, rather than assuming one does.
        candidates = []
        blocked = each.get('blocked') or {}
        entered = blocked.get('entered_ns')
        left = blocked.get('returned_ns')
        if entered and left and int(entered) < int(left):
            candidates.append(dict(operation='block-read', entered=int(entered),
                                   returned=int(left)))
        deferred_text = read('state-defer-' + row['phase']) or ''
        armed_ns = grabbed(r'^defer timer_armed_ns (\d+)', deferred_text, re.M)
        fired_ns = grabbed(r'^defer timer_fired_ns (\d+)', deferred_text, re.M)
        if armed_ns and fired_ns and int(armed_ns) < int(fired_ns):
            candidates.append(dict(operation='deferred-timer', entered=int(armed_ns),
                                   returned=int(fired_ns)))
        submitted = grabbed(r'^step defer-submitted (\d+)', deferred_text, re.M)
        completed = grabbed(r'^defer events \d+ res -?\d+ res2 -?\d+ waited_ns \d+ '
                            r'started_ns \d+ completed_ns (\d+)', deferred_text, re.M)
        if submitted and completed and int(submitted) < int(completed):
            candidates.append(dict(operation='deferred-write', entered=int(submitted),
                                   returned=int(completed)))
        published_end = _num('published_end')
        def brackets(one):
            return (published is not None and published_end is not None and
                    one['entered'] < published and one['returned'] > published_end)
        # Prefer an interval that spans the whole publication; otherwise the
        # earliest one recorded, so a phase that straddled nothing still says
        # which operation was closest to the switch.
        interval = (next((one for one in candidates if brackets(one)), None) or
                    (candidates[0] if candidates else None))
        row['operations_stamped'] = len(candidates)
        # In flight at the publication: entered before it began and exited
        # after it ended. A publication the loader never stamped leaves the
        # verdict unknown rather than passing.
        row['in_flight_at_publication'] = (
            None if (interval is None or published is None or published_end is None)
            else brackets(interval))
        row['in_flight_operation'] = interval and interval['operation']
        row['in_flight_entered_ns'] = interval and interval['entered']
        row['in_flight_returned_ns'] = interval and interval['returned']
        row['publication_ns'] = published
        row['publication_end_ns'] = _num('published_end')
        row['detach_ns'] = detached
        # The version the witness recorded for that interval: every hardware
        # hit in a phase names the one program that phase published, and the
        # receipt's own program id says whether that is the image's body or
        # the changed one. `bodies_recorded` is the number of DISTINCT
        # program ids the phase's hits name, so "one body from entry to exit"
        # is a count in the record rather than a consequence of there having
        # been a single hit: a phase whose probe ran under two bodies would
        # read 2 here even though both hits are real.
        hits = [hit for hit in by_phase.get(row['phase'], []) if hit.get('hardware_hit')]
        bodies = {hit.get('program_id') for hit in hits if hit.get('program_id')}
        row['bodies_recorded'] = len(bodies)
        hit = hits[0] if hits else None
        row['in_flight_body'] = hit and hit.get('program_id')
        row['in_flight_body_task'] = hit and hit.get('task_comm')
        # A holder is written "function:<name>"; the receipt names the bare
        # function, so the two are compared with that prefix removed.
        holder = str(row.get('component') or '').partition(':')[2] or str(row.get('component') or '')
        phase_body = next((receipt['program_id'] for receipt in versions.get(row['phase'], [])
                           if receipt['function'] == holder), None)
        row['in_flight_body_matches_phase'] = (
            None if (hit is None or phase_body is None)
            else row['in_flight_body'] == phase_body)
        # Whether the body that ran is the changed version or the image's own,
        # read from the two sides' published program ids for that function:
        # left publishes the pair's changed body and right the image's, and a
        # refused phase published neither, so the identity is unknown there.
        image_body = published_ids['right'].get(holder)
        row['in_flight_body_changed'] = (
            None if (row['in_flight_body'] is None or not image_body)
            else row['in_flight_body'] != image_body)
    (out/'observations.json').write_text(json.dumps(result, indent=2)+chr(10))
    with (out/'scoped.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return result


def report_retained(raw, out):
    """Publish the saved control durations, application gaps and reclamation."""
    result = json.loads((raw/'observations.json').read_text())
    out.mkdir(parents=True, exist_ok=True)
    phases, reclaims, baselines = [], [], {}
    for phase in result['phases']:
        name = phase['phase']
        state = result['state'][name]
        switch = state['switch']
        def duration(start, end):
            return int(switch[end])-int(switch[start]) if switch.get(start) is not None and switch.get(end) is not None else None
        baseline_key = name.rsplit('-', 1)[-1]
        baselines[baseline_key] = state['pause_baseline']
        phases.append(dict(phase=name, component=phase['component'], cgroup=phase['cgroup'],
            publish_ns=duration('published', 'published_end'),
            detach_ns=duration('detached', 'detached_end'),
            **{'pause_'+k: v for k, v in state['pause'].items()},
            baseline_key=baseline_key,
            **{'baseline_'+k: v for k, v in state['pause_baseline'].items()}))
        lookups = result['post_detach_lookups'][name]
        memory = next((r for r in lookups if 'vmalloc_before' in r), {})
        immediate = {r['program_id']: r['query_rc'] for r in lookups if 'query_rc' in r}
        for record in lookups:
            if 'present' in record:
                reclaims.append(dict(phase=name, component=phase['component'],
                    immediate_query_rc=immediate.get(record['program_id']),
                    **record, vmalloc_before=memory.get('vmalloc_before'),
                    vmalloc_after=memory.get('vmalloc_after'),
                    vmalloc_returned=memory.get('vmalloc_returned')))
    write_csv(out/'pauses.csv', phases)
    write_csv(out/'reclamation.csv', reclaims)
    def distribution(values):
        values = [int(v) for v in values if v is not None]
        return dict(n=len(values), minimum=min(values) if values else None,
                    median=statistics.median(values) if values else None,
                    maximum=max(values) if values else None)
    summary = dict(raw=str(raw), phases=len(phases),
        publish_ns=distribution(r['publish_ns'] for r in phases),
        detach_ns=distribution(r['detach_ns'] for r in phases),
        application_max_gap_ns=distribution(r['pause_max_ns'] for r in phases),
        baseline_max_gap_ns=distribution(r.get('max_ns') for r in baselines.values()),
        immediate_id_present=sum(r['immediate_query_rc'] == 0 for r in reclaims),
        delayed_id_present=sum(r['present'] for r in reclaims),
        delayed_id_absent=sum(not r['present'] and r['errno'] == 2 for r in reclaims),
        vmalloc_returned_bytes=distribution(r['vmalloc_returned'] for r in reclaims),
        scope='Control-operation durations are not global stop times. Application maxima include host scheduling and a four-second observation. Delayed ID query is after3s; vmalloc is read after another3s. vmalloc samples match the existing probe caller strings, not per-program physical pages.')
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    return summary


RETIRED = r'''phase=$1
bb=/bin/busybox
: > /output/reclaim-$phase
ordinal=0
while IFS="$($bb printf '\t')" read -r kind program id address length identity rc; do
 [ "$kind" = jit ] && [ "$rc" = 0 ] && [ "$identity" = btf_function ] || continue
 ordinal=$((ordinal+1))
 participant=withdraw-$phase-$ordinal
 $bb printf 'COMPOSE_RETIRED_BEGIN %s %s %s %s %s %s %s\n' "$ordinal" "$participant" "$id" "$address" "$length" "$identity" "$$" > /dev/ttyS0
 while [ ! -f /output/m10-retired-go-$participant ]; do $bb sleep .01; done
 /compose-state reclaim 3 "$id" >> /output/reclaim-$phase 2>&1
 $bb printf 'COMPOSE_RETIRED_DONE\n' > /dev/ttyS0
 while [ ! -f /output/m10-retired-release-$participant ]; do $bb sleep .01; done
done < /output/$phase.loader.log
'''


def network_files(a, out, files):
    """Map the existing M10 probes/packages into the continuous-client guest."""
    import shutil
    pair=json.loads(a.m10_pair.read_text());components=pair['components']
    (out/'m10-pair.json').write_text(a.m10_pair.read_text())
    for name,text in [('workload.sh',WORKLOAD),('start.sh',START),('snap.sh',SNAP)]:
        target=out/name;target.write_text(text);files[name]=target
    witness=WITNESS.replace('read -r reply < /dev/ttyS0 || reply=none',
        'while [ ! -f /output/m10-go-$phase-$ordinal ]; do $bb sleep .01; done; reply=COMPOSE_WITNESS_GO',1)
    witness=witness.replace('read -r reply < /dev/ttyS0 || reply=none',
        'while [ ! -f /output/m10-release-$phase-$ordinal ]; do $bb sleep .01; done; reply=COMPOSE_WITNESS_RELEASE',1)
    target=out/'w.sh';target.write_text(witness);files['w.sh']=target
    for name,source in [('tcp-inq','tcp-inq.c'),('loop-ctl64','loop_ctl64.S')]:
        target=out/name
        subprocess.run(['clang-18','-static','-O2',*(['-nostdlib']if name=='loop-ctl64'else[]),
            str(ROOT/'experiments/usecases/component-composition'/source),'-o',str(target)],check=True)
        files[name]=target
    workload=a.tree/'inputs/workloads'
    subprocess.run(['make','-j4','-f',str(ROOT/'runtime/measure/Makefile'),'T='+str(a.tree),
        str(workload/'compose-state'),str(workload/'shared.dat')],check=True)
    from tools.toolchain import HOME
    files.update({'compose-state':workload/'compose-state','shared.dat':workload/'shared.dat',
                  'image-link':HOME/'llvm-bpf/bin/image-link'})
    target=out/'retired.sh';target.write_text(RETIRED);files['retired.sh']=target
    for index,component in enumerate(components):
        for folder,version in zip(['image','changed'],component['versions']):
            package=json.loads((Path(version['candidate'])/'files.json').read_text())
            files.update({folder+'/'+str(index)+'/'+name:Path(path)for name,path in package.items()})


def network_launch(a):
    """Keep the original M10 phase probes while one owner reads serial commands."""
    script=launch(a.m10_rounds,0,True,4,switch_markers=True)
    script=script.replace('$bb losetup /dev/loop0 /disk.img\n$bb mount -t ext4 /dev/loop0 /data',
                          '$bb mount -t ext4 /dev/vda /data')
    script=script.replace('$bb losetup -d /dev/loop0','true')
    script=script.replace('say packages-merged',
        'say packages-merged\necho M10_SCOPE_IDS $($bb stat -c %i /sys/fs/cgroup/left) $($bb stat -c %i /sys/fs/cgroup/right) > /dev/ttyS0')
    script=re.sub(r'\$bb sh -c "/compose-state reclaim 3 \$ids" > /output/reclaim-([^\s]+) 2>&1 \|\| :',
        lambda m:'$bb sh /retired.sh '+m[1],script)

    script=script.replace('read -r reply < /dev/ttyS0',
        'while [ ! -f /output/m10-closed ]; do $bb sleep .01; done')
    script=script.replace('exec 2>/output/controller.stderr',
        'exec 2>/output/m10-controller.stderr\n$bb cat /proc/meminfo > /output/m10-meminfo-0')
    return ("(\nwhile [ ! -f /output/host-load-active ]; do /bin/busybox sleep .05; done\n"+
        "trap 'rc=$?; echo $rc > /output/m10-controller.rc; /bin/busybox touch /output/upgrade-done; echo CS2_UPGRADE_DONE > /dev/console' EXIT\n"+
        script+'\n) &\nupgrade_pid=$!\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--pair', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--rounds', type=int, default=2)
    parser.add_argument('--hold', type=int, default=20)
    parser.add_argument('--seconds', type=int, default=0)
    parser.add_argument('--report-only', action='store_true', help='read saved observations; no build or guest')
    parser.add_argument('--report-out', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--combined', action='store_true',
                        help='one transaction per side covering every component. '
                             'A load failure still aborts the side: --keep-native '
                             'retains only an object whose JIT image is missing')
    parser.add_argument('--witness', action=argparse.BooleanOptionalAction, default=True,
                        help='record which version actually executed (default on)')
    parser.add_argument('--verified-only', action='store_true',
                        help="case study 2: the changed side's publication accepts "
                             "only verified versions, so a body the verifier refuses "
                             "is refused for that scope (no trusted retry)")
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(raw=str(args.tree/'raw/components'/args.run),
                              report_out=str(args.report_out), report_only=args.report_only)))
        return 0
    if args.report_only:
        print(json.dumps(report_retained(args.tree/'raw/components'/args.run, args.report_out)))
        return 0
    tree, pair = args.tree.resolve(), json.loads(args.pair.read_text())
    out = tree/'raw/components'/args.run
    out.mkdir(parents=True, exist_ok=True)
    # A pair.json holds one class or several; every component contributes a
    # changed body and the image's own body, and each side publishes the
    # union of its components' packages in one transaction.
    components = pair.get('components') or [pair]
    changed = {}
    for component in components:
        changed[component['holder']] = next(
            version for version in component['versions']
            if version['release'] != component['versions'][0]['release'])
    # The 64-bit helper for the loop driver's control path, built from its own
    # assembly so it needs no libc.
    loop64 = out/'loop-ctl64'
    subprocess.run(['clang-18', '-nostdlib', '-static', '-o', str(loop64),
                    str(ROOT/'experiments/usecases/component-composition/loop_ctl64.S')], check=True)
    tcp_inq = out/'tcp-inq'
    subprocess.run(['clang-18', '-static', '-O2',
                    str(ROOT/'experiments/usecases/component-composition/tcp-inq.c'), '-o', str(tcp_inq)],
                   check=True)
    files = {'image-link': tool_path('image-link'),
             'disk.img': tree/'inputs/workloads/e7/lower.img',
             'workload.sh': out/'workload.sh', 'start.sh': out/'start.sh',
             'compose-state': tree/'inputs/workloads/compose-state',
             'shared.dat': tree/'inputs/workloads/shared.dat',
             'snap.sh': out/'snap.sh', 'w.sh': out/'w.sh', 'tcp-inq': tcp_inq,
             'loop-ctl64': loop64}
    subprocess.run(['make', '-f', str(ROOT/'runtime/measure/Makefile'), 'T='+str(tree),
                    str(tree/'inputs/workloads/compose-state')], check=True)
    (out/'workload.sh').write_text(WORKLOAD)
    (out/'start.sh').write_text(START)
    (out/'snap.sh').write_text(SNAP)
    (out/'w.sh').write_text(WITNESS)
    # Both sides use the same package file names, so each component gets its
    # own guest directory and each side its own subdirectory below it.
    # image-link resolves a plan's relative object names beside the plan, so
    # every component's package gets its own directory and its own plan.
    for index, component in enumerate(components):
        image = next(version for version in component['versions']
                     if version['release'] == component['versions'][0]['release'])
        for folder, version in (('changed', changed[component['holder']]), ('image', image)):
            package = json.loads((Path(version['candidate'])/'files.json').read_text())
            for name, path in package.items():
                source = Path(path)
                # The plan names its own object; keep that name exactly and
                # let the component's directory keep the names apart.
                target = 'image.tsv' if name.startswith('image.tsv') else source.name
                files[f'{folder}/{index}/{target}'] = source
    script = launch(args.rounds, args.hold, args.witness, len(components), args.combined,
                    verified_only=args.verified_only)
    subprocess.run(['bash', '-n'], input=script, text=True, check=True)
    (out/'launch.sh').write_text(script)
    (out/'pair.json').write_text(args.pair.read_text())
    observer = JitObservation(out/'gdb', out) if args.witness else None
    buffer, active = b'', ''
    def serial(process, data):
        nonlocal buffer, active
        buffer += data
        while b'\n' in buffer:
            line, buffer = buffer.split(b'\n', 1)
            line = line.strip().decode(errors='replace')
            line = line[line.find('COMPOSE_'):] if 'COMPOSE_' in line else line
            reply = None
            if line.startswith('COMPOSE_PHASE '):
                active = line.split()[1]
            elif line.startswith('COMPOSE_WITNESS_BEGIN '):
                fields = line.split()[1:]
                observer.begin(fields)
                # The witness line carries its own phase (field 2). The
                # COMPOSE_PHASE marker for a phase is printed after the loader
                # log is read, so using the stream's last phase attributed
                # every hit to the PREVIOUS phase and made a real hit read as
                # "not executed" (measured 2026-11-13: all 18 rows had
                # hardware_hit True while three phases reported 0).
                observer.row['composition_phase'] = fields[1] if len(fields) > 1 else active
                reply = b'COMPOSE_WITNESS_GO\n'
            elif line == 'COMPOSE_WITNESS_DONE':
                observer.end()
                reply = b'COMPOSE_WITNESS_RELEASE\n'
            elif line == 'COMPOSE_WITNESS_CLOSE':
                if observer.sock is not None:
                    observer.close()
                reply = b'COMPOSE_WITNESS_CLOSED\n'
            if reply:
                process.stdin.write(reply)
                process.stdin.flush()
    extra = ('-gdb', 'unix:'+str(observer.path)+',server=on,wait=off') if observer else ()
    # A boot that panics raises 'guest incomplete' from guest() before the
    # result is written, which used to abort before observer.save() and
    # analyze(): the run recorded nothing at all. Record the failure and let
    # analyze report what the guest did reach - it reads each phase file as
    # optional, so a partial boot still produces observations.json.
    incomplete = None
    # One image, named before it boots, both under the tree's SHARED lock: a
    # rebuild resuming after the baseline would otherwise replace the image
    # between the identity read and the guest (KOPS, 2026-11-14).
    with file_lock(tree/'.lock', fcntl.LOCK_SH):
        if observer is not None:
            # The image's own `current_task` percpu offset and its BTF's
            # task_struct.comm offset: with both, the witness says which task
            # executed the version, so a deferred context (a worker or RCU
            # thread) is distinguishable from the application itself.
            # Read HERE, inside the lease and before the image is named: a
            # rebuild that completes while this runner waits for the lock would
            # otherwise leave the task context from the previous Native beside a
            # guest booted from the newly identified image (KOPS, 2026-11-14).
            from tools.aot.tasks import struct_members
            observer.task_context = dict(
                percpu_offset=current_task_offset(tree),
                comm_offset=struct_members(
                    tree/'inputs/native.vmlinux',
                    dict(task_struct=['comm']))['task_struct.comm'])
        image = tree/'inputs'/'aot.bzImage'
        stat = image.stat() if image.is_file() else None
        (out/'images.json').write_text(json.dumps(dict(aot=dict(
            size=stat.st_size if stat else None,
            mtime=datetime.fromtimestamp(stat.st_mtime, timezone.utc)
            .isoformat(timespec='seconds') if stat else None)), indent=1) + '\n')
        try:
            guest(out/'staging', out, tree/'inputs/aot.bzImage', files, script, 'guest',
                  # 8 GiB, not 4: the per-CPU areas sit just above the 4 GiB mark
                  # (0xffff888105b8... maps to 4187 MiB), and the witness reads
                  # current_task through the direct map with a physical read, which
                  # QEMU refuses past the end of RAM.
                  memory_mib=8192, retire_staging=True, on_serial=serial,
                  extra_qemu_args=extra, timeout_seconds=1800)
        except RuntimeError as error:
            if 'guest incomplete' not in str(error):
                raise
            incomplete = str(error)
    if observer is not None:
        observer.save()
    if incomplete:
        (out/'incomplete.json').write_text(json.dumps({'reason': incomplete}) + '\n')
    result = analyze(out, args.rounds, pair, components, args.combined)
    print(json.dumps(dict(incomplete=incomplete, observations=str(out/'observations.json'),
                          cgroup=result['cgroup_mount_rc'], left=result['left_rc'],
                          right=result['right_rc'],
                          phases=[dict(phase=row['phase'], rc=row['loader_rc'],
                                       linked=row['linked_entries'],
                                       restored=row['restored_entries'],
                                       continuing=row['same_processes'],
                                       executed=row['methods_executed'])
                                  for row in result['phases']])))
    # A phase completes when its publication published and restored around
    # continuing applications, or when the scope refused the version it was
    # offered (a verified-only publication's own verdict, errno named). Both
    # are answers; anything else is a failure.
    def answered(row):
        published = (row['loader_rc'] == '0' and bool(row['linked_entries']) and
                     bool(row['restored_entries']) and bool(row['same_processes']))
        refused = bool(row['refused']) and row['refusal_error'] is not None
        return published or refused
    return 0 if (incomplete is None and all(answered(row) for row in result['phases'])) else 1
if __name__ == '__main__':
    raise SystemExit(main())
