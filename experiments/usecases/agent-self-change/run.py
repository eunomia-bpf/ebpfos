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
# The mkdir must be checked. Job 936 wrote each reader's pid to
# /sys/fs/cgroup/<side>/cgroup.procs with no error, and both readers then
# reported "0::/" from /proc/self/cgroup -- the ROOT cgroup. A missing directory
# makes that write land in the root's own cgroup.procs, which succeeds as a
# no-op, so the run compared a cgroup against itself and its two sides could
# only ever agree. Refuse to continue without both directories.
$bb mkdir -p /sys/fs/cgroup/switched /sys/fs/cgroup/sibling || :
for side in switched sibling; do
  if [ ! -d /sys/fs/cgroup/$side ]; then
    say cgroup-missing-$side
    $bb ls /sys/fs/cgroup > /output/cgroup.list 2>/dev/null || :
    echo failed > /output/done
    exit 1
  fi
done
$bb cat /proc/self/mountinfo > /output/mountinfo 2>/dev/null || :
$bb cat /proc/self/cgroup > /output/cgroup.self 2>/dev/null || :
$bb ls -a /sys/fs/cgroup > /output/cgroup.list 2>/dev/null || :
say cgroups-ready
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
# 8 KB, not 32. The reset the two bodies disagree about is reached when the
# writer passes the reader INSIDE a page (rb_iter_head_event, ring_buffer.c:3296,
# `if (iter->head > commit - 8) goto reset`), and a page is 4 KB, so the writer
# only has to advance one sub-buffer while the reader sits still. At 32 KB the
# buffer held ~2,300 events across 8 pages and a step pause of 50 ms advanced
# the writer by well under a page, so no reset occurred in 40 steps (jobs 945).
# 8 KB = 2 pages: the writer wraps a page continuously (~6,700 events/s over
# 2,300 events/lap = about three laps a second), so a reader that pauses is
# passed inside a page almost every step.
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
# Read ONE CPU's file, not the merged `trace`. With cpu_file >
# RING_BUFFER_ALL_CPUS, __find_next_entry (trace.c:2396-2401) peeks that cpu
# directly and passes `missing_events` through untouched -- no `lost_events`
# local shared across a per-CPU loop, and no losing-CPU discard. That makes the
# report a property of one iterator, which is exactly what the two bodies
# disagree about. The merged file's behaviour is in the README's code trace.
# The MERGED file, deliberately. On a per-CPU file every step either yields an
# event (which advances and clears missed_events under both bodies) or reports a
# drop with no event; jobs 948/949 showed the per-CPU file giving identical
# readings on both sides for exactly that reason. The bodies differ only at a
# losing CPU's peek in the merged walk, so this must read $TR/trace.
TRFILE=$TR/trace
say read-merged
# PIN prefixes every writer command. It must never be empty: run 950 set an
# empty prefix and the loop then tried to execute `taskset -c 0 ...` directly,
# which that guest does not have, so it died before writers-started. $bb always
# exists in the cpio.
PIN="$bb"
PINS_CPU=no
if $bb taskset -c 0 $bb true 2>/dev/null; then PIN="$bb taskset"; PINS_CPU=yes; fi
say pin-$PINS_CPU
echo 1 > $TR/tracing_on
# One writer per CPU. Each iteration crosses into the kernel on a syscall and
# yields, so whichever event was enabled above fires on every CPU: sched_switch
# on the yields, irq_handler_* on the timers, timer_start on the clock reads.
# Running, not a measurement. Their pids are kept because `wait` with no
# argument waits for every background job, and these never exit -- that hung a
# run at this line (job 929).
writers=
for c in 0 1 2; do
  # taskset is optional: when the cpio lacks it the writers simply run
  # unpinned, which still produces events on several CPUs.
  if [ "$PINS_CPU" = yes ]; then
    $PIN -c $c $bb sh -c 'while :; do /bin/busybox true; cat /proc/uptime > /dev/null; /bin/busybox sleep 0.001 2>/dev/null || :; done' &
  else
    $bb sh -c 'while :; do /bin/busybox true; cat /proc/uptime > /dev/null; /bin/busybox sleep 0.001 2>/dev/null || :; done' &
  fi
  writers="$writers $!"
done
if [ -z "$writers" ]; then say no-writer; fi
say writers-started
$bb cat /proc/uptime > /output/switch-before.uptime
# The readers must run WHILE the publication is live. image-link detaches its
# link on exit (runtime/link/image_link.c:899-903 calls bpf_link_detach and
# prints "restored"), so a reader started after it exits is reading a kernel
# with the change already removed -- which is what every run before this one
# did: publish-done, then the readers. The patch was gone before the first
# read, and the two sides could only ever agree.
#
# The workload keeps the terminal occupied while the link is live; the reads
# happen from background shells started below, during this window.
/image-link --result /output/one.transaction.json --jit-metadata \
  --cgroup /sys/fs/cgroup/switched \
  /changed/image.tsv -- $bb sleep @LIVE@ > /output/publish.log 2>&1 &
linkpid=$!
say publish-started
# Give the link time to install before the readers open the trace file.
$bb sleep 1 2>/dev/null || :
$bb cat /output/one.transaction.json > /dev/ttyS0 2>/dev/null || :
# The loaded body's address, from the loader itself, printed BEFORE the reads so
# the host can arm a hardware breakpoint at it. Without this, "the change was
# live" is argued from the receipt and the serial order; with it, the read is
# shown to have entered the published body. Format (runtime/link/image_link.c:
# 642-652): jit <program> <id> <address-hex> <length> <identity> <rc>.
$bb cat /output/publish.log | $bb sed -n 's/^jit\t/jit /p' > /dev/ttyS0 2>/dev/null || :
$bb cat /proc/uptime > /output/switch-after.uptime
# Both readers do the same work, from their own cgroup, at the same time. Each
# runs in a subshell so `echo $$` names the process that will do the reads:
# $! of the background job is the subshell, and $$ inside it is that subshell's
# pid, which is what cgroup.procs must receive. A single top-level function
# called twice would put the same pid in both cgroups, and the second write
# would move the first reader out of its scope.
# Two reads through ONE open, which is the state the two bodies disagree about.
# Independent opens hide the difference: jobs 931-933 took 10-30 separate `cat`
# reads per side and saw 0-2 hits, in no stable direction, because each open
# starts a fresh iterator and never observes the read-then-clear. tworead keeps
# one file description for the whole repetition, so its second read asks the
# same per-CPU iterator that the first read already cleared.
# One process per side, as a real child shell. Neither shell here can name a
# subshell's own pid: measured on the host, `( echo $$ )` prints the PARENT
# pid in sh, in bash and in busybox ash, and busybox ash has no BASHPID
# either. So `( echo $$ > cgroup.procs )` writes one pid twice and no reader
# ever joins its own cgroup -- which is what jobs 936 and 937 did, both
# reporting "0::/" from /proc/self/cgroup while the directories existed.
#
# A child `sh -c` is a distinct process, and its $$ really is its own pid. Each
# side is therefore its own shell: it joins, it reads, and the probe's scope
# line confirms which cgroup the kernel says it ended up in.
join_and_read() {
  side=$1
  tr=$2
  $bb sh -c 'echo $$ > /sys/fs/cgroup/$1/cgroup.procs || echo join-failed-$1 >&2; \
              exec /tworead $2 /output $1 @REPS@ /$1' sh "$side" "$tr" \
      > /output/$side.probe 2> /output/$side.probe.stderr &
}
# The reader must start behind the writer, and the buffer must already hold
# events, or no iteration reaches the reset path that sets missed_events. Job 939
# reported twenty clean "0 0" reads per side with distinct scopes and an EMPTY
# precheck: the buffer had nothing in it, so the zeros were about the buffer,
# not about the two bodies. Record the count and say so.
$bb cat $TRFILE > /output/precheck.txt 2>/dev/null || :
entries=$($bb grep -m1 'entries-in-buffer/entries-written:' /output/precheck.txt 2>/dev/null) || :
if [ -n "$entries" ]; then say trace-$entries; else say trace-empty; fi
# The reader must already be behind. The buffer holds 2,318 entries of the
# 15,771 written in a run this shape, i.e. it came round several times; the
# reader's first chunk should land inside that, not at an empty head.
$bb sleep 1 2>/dev/null || :
join_and_read switched $TRFILE
readers="$!"
join_and_read sibling $TRFILE
readers="$readers $!"
# Wait for the two readers, then for the link: the readers must finish inside
# the live window, and image-link's exit is what restores the change.
for r in $readers; do wait $r || :; done
# The readers are done HERE, before the link is waited on, so this marker is the
# one that proves the reads happened inside the live window. readers-done was
# printed after publish-done and said the opposite of what it looked like.
say reads-complete
wait $linkpid || say link-failed
say publish-done
for w in $writers; do kill $w 2>/dev/null || :; done
say run-complete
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
    parser.add_argument('--witness', action='store_true',
                        help='arm a hardware breakpoint at the published body '
                             'and record RIP (perturbs timing)')
    parser.add_argument('--witness-program', default=None,
                        help='which published program to put the breakpoint on; '
                             'no default, because ring_buffer_iter_dropped never '
                             'runs in this guest and the case study now uses E7 '
                             '(uc2-agent-self-change/e7-fileattr). The guest '
                             'prints one jit line per program and only one '
                             'breakpoint can be armed on a vCPU)')
    parser.add_argument('--seconds', type=int, default=600)
    args = parser.parse_args()
    if args.witness and not args.witness_program:
        parser.error('--witness needs --witness-program: ring_buffer_iter_dropped is stopped (coordinator 2026-11-15); the agent case study uses E7')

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
    # The link must stay live for the whole read window: 30 steps at 150 ms plus
    # one second of lead-in, with slack. Too short a window restores the change
    # mid-measurement, which is the failure the ordering fix was for.
    live = max(4, int(args.repetitions * 0.25) + 3)
    launch = (LAUNCH.replace('@REPS@', str(args.repetitions))
                    .replace('@LIVE@', str(live)))
    (out / 'launch.sh').write_text(launch)
    subprocess.run(['sh', '-n'], input=launch, text=True, check=True)

    files = {'image-link': image_link, 'tworead': compile_probe(out)}
    # The witness is optional and off by default: it stops the vCPU to read RIP,
    # so it perturbs timing and must not run in a plain comparison.
    observer, extra = None, ('-cpu', args.cpu)
    if args.witness:
        from tools.kvm_guest.observation import JitObservation
        observer = JitObservation(out / 'gdb', out)
        extra = (*extra, '-gdb', 'unix:' + str(observer.path) + ',server=on,wait=off')
    for name in pd_paths(package):
        files['changed/' + name] = package / name
    # One launcher writes what both sides read; the package is the change.
    from tools.kvm_guest import guest
    started = time.monotonic()
    def serial(process, data):
        """Arm a breakpoint at the published body when the loader names it.

        The guest prints `jit <program> <id> <hex-address> <length> <identity>
        <rc>` from /output/publish.log before any read. Arming there is what
        makes the witness an entry witness: the breakpoint is in place before
        the probe touches the trace file, so a hit proves the read entered the
        body the loader published.
        """
        buffer = serial.buffer + data.decode(errors='replace')
        while '\n' in buffer:
            line, buffer = buffer.split('\n', 1)
            fields = line.split()
            # The loader names every program it published; the change alters
            # one of them, and a vCPU has one breakpoint, so arm that one.
            # 1 = program number (field 2 holds the numeric bpf id).
            if (len(fields) == 7 and fields[0] == 'jit' and fields[6] == '0'
                    and fields[1] == args.witness_program):
                observer.begin([1, 'read', fields[2], fields[3], fields[4],
                                fields[5], 0])
        serial.buffer = buffer
    serial.buffer = ''
    guest(tree / 'raw/usecases' / (args.run + '-work'), out, image, files, launch,
          args.run, memory_mib=args.memory, timeout_seconds=args.seconds,
          extra_qemu_args=extra, on_serial=serial if observer else None)
    if observer:
        observer.end(); observer.close(); observer.save()
    verdict = summarise(out, args.run)
    (out / 'summary.json').write_text(json.dumps(dict(
        package=str(package), seconds=round(time.monotonic() - started, 1),
        repetitions=args.repetitions, **verdict), indent=2) + '\n')
    print(json.dumps(verdict, indent=2))
    # Success is: the probe ran on both sides, the two sides demonstrably sat in
    # different cgroups, AND both finished while the link was live. A zero count
    # is a finding; two sides in one cgroup is not, because there is nothing to
    # compare; and reads taken after image-link exited measured a kernel with the
    # change already restored, which is how nine runs reported "no difference"
    # with the patch gone. The serial order publish-started -> readers -> done is
    # the evidence for the window, so it is a precondition, not a note.
    ran = bool(verdict['repetitions']['switched'] and verdict['repetitions']['sibling'])
    return 0 if ran and verdict['scopes_distinct'] and verdict['read_under_link'] else 1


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


def compile_probe(out):
    """Build the two-read probe as one static binary.

    Static because the guest root is a cpio with busybox and nothing else: no
    libc to link against at run time. Built into the run folder so the guest gets
    the exact binary the run used, and rebuilt only when the source is newer.
    """
    source = Path(__file__).with_name('tworead.c')
    binary = out / 'tworead'
    if not binary.is_file() or binary.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(['cc', '-O2', '-static', '-o', str(binary), str(source)], check=True)
    return binary


def summarise(out, run):
    """Read the probe's own counts from the guest archive.

    tworead prints one line per repetition: "<tag> <i> <first> <second>", the
    number of "[LOST EVENTS]" occurrences in the first and the second read
    through the SAME open. The defect is a read-then-clear, so the claim is
    about the second read: under the buggy body the first read consumes the
    indication and the second sees none; under the fixed body it survives.
    """
    import tarfile
    first = {'switched': 0, 'sibling': 0}
    second = {'switched': 0, 'sibling': 0}
    reports = {'switched': [], 'sibling': []}
    repeated = {'switched': 0, 'sibling': 0}
    repetitions = {'switched': 0, 'sibling': 0}
    scope = {'switched': [], 'sibling': []}
    receipt = None
    archive = out / (run + '-output.tar.gz')
    if archive.is_file():
        with tarfile.open(archive) as tar:
            for member in tar.getmembers():
                name = Path(member.name).name
                if not member.isfile():
                    continue
                if name == 'one.transaction.json':
                    handle = tar.extractfile(member)
                    if handle:
                        try:
                            receipt = json.loads(handle.read().decode())
                        except ValueError:
                            receipt = {'parse': 'failed'}
                    continue
                if not name.endswith('.probe'):
                    continue
                side = name[:-len('.probe')]
                if side not in first:
                    continue
                handle = tar.extractfile(member)
                text = handle.read().decode(errors='replace') if handle else ''
                for line in text.splitlines():
                    fields = line.split()
                    if len(fields) >= 3 and fields[0] == side and fields[1] == 'scope':
                        scope[side].append(' '.join(fields[2:]))
                        continue
                    if len(fields) != 4 or fields[0] != side:
                        continue
                    if fields[2] == 'setup':
                        continue
                    try:
                        lost = int(fields[2])
                    except ValueError:
                        continue
                    repetitions[side] += 1
                    if lost:
                        first[side] += 1
                        # Field 3 names the CPUs that reported, comma
                        # separated. A repeat from one CPU is the
                        # difference the fix makes (trace.c:2376 keeps one
                        # lost_events across the per-CPU loop, and the
                        # buggy body clears as it reports); a single report
                        # from a CPU can happen under either body.
                        cpus = [c for c in fields[3].split(',') if c != '-']
                        reports[side].append(cpus)
                        if any(cpus.count(c) > 1 for c in set(cpus)):
                            repeated[side] += 1
    # The comparison only means something if the two readers really sat in
    # different cgroups. Each side now reports its own /proc/self/cgroup, so a
    # silent failure to join shows up as identical scopes instead of as two
    # identical counts with no explanation.
    distinct = bool(scope['switched'] and scope['sibling']
                    and set(scope['switched']) != set(scope['sibling']))
    # Did both readers finish before the link was restored? The launcher prints
    # publish-started before the workload and publish-done after it, and waits
    # for the readers in between, so the serial order answers it directly.
    under_link = False
    try:
        import gzip
        log = out.parent.joinpath(run + '-guest', 'serial.log')
        text = (gzip.decompress(log.read_bytes()) if log.suffix == '.gz'
                else log.read_bytes()).decode(errors='replace')
        start = text.rfind('publish-started')
        done = text.rfind('publish-done')
        # reads-complete is printed after the readers are waited for and BEFORE
        # the link is waited on, so start < reads-complete < done is exactly the
        # statement "the reads happened while the link was live".
        reads = text.rfind('reads-complete')
        under_link = 0 <= start < reads < done
    except (OSError, EOFError):
        under_link = False
    return {'repetitions': repetitions,
            'lost_first': first, 'lost_second': second,
            'reports': reports, 'repeated': repeated,
            'scope': scope, 'scopes_distinct': distinct,
            'read_under_link': under_link,
            'receipt': receipt}


if __name__ == '__main__':
    sys.exit(main())