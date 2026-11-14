"""Agent case study: one task publishes a changed kernel body into its own scope,
a sibling task keeps the image's body, and the difference is observed through a
file read rather than a counter.

The change is a real upstream fix, used backwards as the change: pair 87 of the
retained corpus, "ring-buffer: Fix reporting of missed events in iterator"
(kernel fbbc72db89a5, upstream a254b6d13b0e). The package's `old` version is the
buggy text, which reads `iter->missed_events`, clears it and returns it; the fix
only returns it and clears in rb_iter_reset / ring_buffer_iter_advance.

The observable is a line a user reads. Reading the trace file walks
s_next -> trace_find_next_entry_inc -> __find_next_entry, which peeks every CPU
(trace.c:2402-2415) and keeps the winning CPU's lost_events; print_trace_line
then writes "CPU:%d [LOST EVENTS]" (trace.c:3199-3204). Under the old body each
per-CPU peek clears the flag even when its CPU loses the timestamp comparison, so
the indication is consumed by whichever peek ran first.

So the run needs two CPUs producing events, a reader that lags the writer, and
the same trace buffer read by both a switched task and a sibling on the image's
own body. One guest, one publication, one comparison.

usage:
  python3 experiments/usecases/agent-self-change/run.py --tree T --run NAME \
      [--package DIR] [--repetitions 8]
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

# The change, as the corpus retains it. Both versions carry all three functions
# the fix touches, because the clear moved between them.
DEFAULT_PACKAGE = 'inputs/real-fixes/fbbc72db89a5da91ab7872082e05f96be0ecc5d4/current-admission/old-0/prepared'

# Two cgroups, one publication into the first, both reading the same trace
# buffer. The reader loop runs while the writer keeps producing, so the reader
# falls behind and the iterator's reset path sets missed_events.
LAUNCH = r'''exec 2> /output/controller.stderr
set -eu
bb=/bin/busybox
say() { $bb printf 'AGENT %s\n' "$1" > /dev/ttyS0 2>/dev/null || :; }
$bb ln -s busybox /bin/sh || :
$bb stty -F /dev/ttyS0 raw -echo || :
$bb mkdir -p /sys/fs/cgroup /output /trace /tmp
$bb mount -t tmpfs none /tmp
if $bb mount -t cgroup2 none /sys/fs/cgroup 2> /output/cgroup.stderr; then
  say cgroup2-mounted
else
  say cgroup2-failed
  $bb cat /output/cgroup.stderr > /dev/ttyS0 || :
  exit 1
fi
$bb mkdir -p /sys/fs/cgroup/switched /sys/fs/cgroup/sibling
[ -f /etc/passwd ] || { $bb mkdir -p /etc; echo 'root:x:0:0:root:/root:/bin/sh' > /etc/passwd; echo 'root:x:0:' > /etc/group; }
TR=
# tracefs, probed rather than assumed. Job 929 printed `tracefs-at-` with an
# empty path: the mount failed and the fallback directory did not exist, so every
# later write and read silently addressed /tracing_on and /trace. Try the
# tracefs type in both places it can be, then accept a root only when
# tracing_on is really there.
for candidate in /sys/kernel/tracing /trace /sys/kernel/debug/tracing; do
  $bb mkdir -p $candidate || :
  $bb mount -t tracefs tracefs $candidate 2>> /output/tracefs.stderr || :
  if [ -f $candidate/tracing_on ]; then TR=$candidate; break; fi
done
if [ -z "$TR" ]; then
  $bb mount -t debugfs none /sys/kernel/debug 2>> /output/tracefs.stderr || :
  for candidate in /sys/kernel/debug/tracing /sys/kernel/tracing; do
    if [ -f $candidate/tracing_on ]; then TR=$candidate; break; fi
  done
fi
if [ -z "$TR" ]; then
  say tracefs-missing
  $bb cat /proc/filesystems > /output/filesystems.txt 2>/dev/null || :
  $bb cat /output/tracefs.stderr > /dev/ttyS0 2>/dev/null || :
  echo failed > /output/done
  exit 1
fi
say tracefs-at-$TR
# A small buffer overflows quickly, which is what puts an iterator into the
# reset path that sets missed_events.
echo 0 > $TR/tracing_on || :
# 32 KB wraps constantly: job 931 showed 16,506 written into an 8,715-entry
# buffer at 128 KB, i.e. two wraps, and only 1 of 10 reads saw the indication.
# A smaller buffer puts every read behind the writer instead of one in ten.
# 8 KB: a few hundred entries. Job 932 at 32 KB wrapped (2,270 in buffer of
# 16,484 written) but only 2 of 30 switched reads reported the indication,
# because a reader that keeps up never leaves the iterator behind. Small enough
# that a single read cannot consume the whole buffer before the writer refills it.
echo 8 > $TR/buffer_size_kb || say buffer-size-refused
echo 0 > $TR/options/record-tgid 2>/dev/null || :
: > $TR/trace
# Events, in the order this image is most likely to carry them. CONFIG_
# FTRACE_SYSCALLS and CONFIG_SCHED_TRACER are both off in the tree's config, so
# the syscalls/ directory may be absent and sched_switch may be present only as a
# tracepoint event; irq_handler_* always exists because the image has those
# tracepoints. The count is checked, because an enabled event is the only thing
# that makes the ring buffer turn over and put an iterator into the reset path.
enabled=0
for ev in sched/sched_switch sched/sched_wakeup irq/irq_handler_entry timer/timer_start; do
  if echo 1 > $TR/events/$ev/enable 2>/dev/null; then
    say event-$ev
    enabled=$((enabled+1))
  fi
done
if [ $enabled -eq 0 ]; then
  say no-event-enabled
  $bb ls $TR/events > /output/events.txt 2>/dev/null || :
  echo failed > /output/done
  exit 1
fi
echo 1 > $TR/tracing_on
# One writer per CPU. Each iteration crosses into the kernel on a syscall and
# yields, so whichever event was enabled above fires on every CPU: sched_switch
# on the yields, irq_handler_* on the timers, timer_start on the clock reads.
# Running, not a measurement. Their pids are kept because `wait` with no
# argument waits for every background job, and these never exit -- that hung a
# run at this line (job 929).
writers=
for c in 1 2 3; do
  $bb sh -c 'while :; do /bin/busybox true; cat /proc/uptime > /dev/null; /bin/busybox sleep 0.001 2>/dev/null || :; done' &
  writers="$writers $!"
done
say writers-started
$bb cat /proc/uptime > /output/switch-before.uptime
/image-link --result /output/one.transaction.json --cgroup /sys/fs/cgroup/switched \
  /changed/image.tsv -- $bb sleep 1
say publish-done
$bb cat /output/one.transaction.json > /dev/ttyS0 2>/dev/null || :
$bb cat /proc/uptime > /output/switch-after.uptime
# Both readers do the same work, from their own cgroup, at the same time. Each
# runs in a subshell so `echo $$` names the process that will do the reads:
# $! of the background job is the subshell, and $$ inside it is that subshell's
# pid, which is what cgroup.procs must receive. A single top-level function
# called twice would put the same pid in both cgroups, and the second write
# would move the first reader out of its scope.
read_trace() {
  side=$1
  tr=$2
  (
    echo $$ > /sys/fs/cgroup/$side/cgroup.procs || say join-failed-$side
    i=0
    # Read the WHOLE buffer, not a prefix. `head -c 200000` opened the file,
    # took ~1,300 lines of a 16,705-entry buffer and closed it, so the iterator
    # never fell behind the writer and never reached the reset path that sets
    # missed_events (measured, job 930: 8 reads per side, zero [LOST EVENTS]).
    # A full read walks every entry the writer has committed, which is what lets
    # the writer pass the iterator's head.
    while [ $i -lt @REPS@ ]; do
      $bb cat $tr/trace > /output/$side-$i.txt 2>/dev/null || :
      # A short pause between reads lets the writer refill the 8 KB buffer, so
      # the next read starts behind rather than already caught up.
      $bb sleep 0.01 2>/dev/null || :
      i=$((i+1))
    done
  )
}
# The reader must start behind the writer, and the buffer must already hold
# events, or no iteration reaches the reset path that sets missed_events.
$bb head -c 200000 $TR/trace > /output/precheck.txt 2>/dev/null || :
if $bb grep -q '^' /output/precheck.txt 2>/dev/null; then say trace-nonempty; else say trace-empty; fi
read_trace switched $TR &
readers="$!"
read_trace sibling $TR &
readers="$readers $!"
# Wait for the two readers only. A bare `wait` also waits for the writers, which
# never exit; job 929 stopped here and never reached the comparison.
for r in $readers; do wait $r || :; done
for w in $writers; do kill $w 2>/dev/null || :; done
say readers-done
echo 0 > $TR/tracing_on
$bb dmesg > /output/dmesg
for f in /output/switched-*.txt /output/sibling-*.txt; do
  [ -f "$f" ] || continue
  if $bb grep -q 'LOST EVENTS' "$f"; then
    say lost-in-$(basename "$f")
  fi
done
echo done > /output/done
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--package', type=Path, default=None,
                        help='prepared package to publish (default: the retained '
                             'ring_buffer old version)')
    parser.add_argument('--repetitions', type=int, default=8,
                        help='trace reads per side')
    parser.add_argument('--memory', type=int, default=2048)
    parser.add_argument('--cpu', default='host')
    parser.add_argument('--image-link', type=Path, default=None)
    parser.add_argument('--seconds', type=int, default=600)
    args = parser.parse_args()

    tree = args.tree.resolve()
    package = (args.package or (tree / DEFAULT_PACKAGE)).resolve()
    if not (package / 'image.tsv').is_file():
        raise SystemExit('%s has no image.tsv; the package is not prepared' % package)
    image = tree / 'inputs/aot.bzImage'
    if not image.is_file():
        raise SystemExit('%s is missing; the tree is not built' % image)
    if args.image_link:
        image_link = args.image_link
    else:
        # One shared build of the loader, never a per-run copy.
        from tools.toolchain import path as tool_path
        image_link = tool_path('image-link')

    out = tree / 'raw/usecases' / args.run
    out.mkdir(parents=True, exist_ok=True)
    launch = LAUNCH.replace('@REPS@', str(args.repetitions))
    (out / 'launch.sh').write_text(launch)
    subprocess.run(['sh', '-n'], input=launch, text=True, check=True)

    files = {'image-link': image_link}
    for name in pd_paths(package):
        files['changed/' + name] = package / name
    # One launcher writes what both sides read; the package is the change.
    from tools.kvm_guest import guest
    started = time.monotonic()
    guest(tree / 'raw/usecases' / (args.run + '-work'), out, image, files, launch,
          args.run, memory_mib=args.memory, timeout_seconds=args.seconds,
          extra_qemu_args=('-cpu', args.cpu))
    verdict = summarise(out, args.run)
    (out / 'summary.json').write_text(json.dumps(dict(
        package=str(package), seconds=round(time.monotonic() - started, 1),
        repetitions=args.repetitions, **verdict), indent=2) + '\n')
    print(json.dumps(verdict, indent=2))
    return 0 if verdict['lost_switched'] or verdict['lost_sibling'] else 1


def pd_paths(package):
    """The files image-link needs beside image.tsv: the objects and frames."""
    names = ['image.tsv']
    for line in (package / 'image.tsv').read_text().splitlines():
        if not line.strip():
            continue
        fields = line.split('\t')
        names.append(fields[0])
        if len(fields) > 4 and fields[4]:
            names.append(fields[4])
    return [n for n in dict.fromkeys(names) if (package / n).is_file()]


def summarise(out, run):
    """Count which side showed the lost-events indication, and read the receipt.

    The guest's /output comes back as <run>-output.tar.gz, not as files beside the
    run folder, so the counts are taken from the archive. Job 930 reported
    reads 0 beside a real 8-per-side run for exactly that reason.
    """
    import tarfile
    lost = {'switched': 0, 'sibling': 0}
    seen = {'switched': 0, 'sibling': 0}
    entries = {'switched': 0, 'sibling': 0}
    receipt = None
    archive = out / (run + '-output.tar.gz')
    if archive.is_file():
        with tarfile.open(archive) as tar:
            for member in tar.getmembers():
                name = Path(member.name).name
                if member.isfile() and name == 'one.transaction.json':
                    handle = tar.extractfile(member)
                    if handle:
                        try:
                            receipt = json.loads(handle.read().decode())
                        except ValueError:
                            receipt = {'parse': 'failed'}
                for side in ('switched', 'sibling'):
                    if member.isfile() and name.startswith(side + '-') and name.endswith('.txt'):
                        seen[side] += 1
                        handle = tar.extractfile(member)
                        text = handle.read().decode(errors='replace') if handle else ''
                        lost[side] += text.count('[LOST EVENTS]')
                        for line in text.splitlines():
                            if line.startswith('# entries-in-buffer/entries-written:'):
                                entries[side] = line.split(':', 1)[1].strip()
                                break
    return {'lost_switched': lost['switched'], 'lost_sibling': lost['sibling'],
            'reads': seen, 'entries': entries, 'receipt': receipt}


if __name__ == '__main__':
    sys.exit(main())