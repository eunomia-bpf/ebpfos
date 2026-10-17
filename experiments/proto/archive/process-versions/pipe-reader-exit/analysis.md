# Blocked reader cleanup during process exit

The run is [`results/px1-pipe-reader-exit-20261010a/`](../../../../../results/px1-pipe-reader-exit-20261010a).
Its complete `console.log.gz` supplies the [adjacent CSV](measurements.csv):
24 cases, 39 columns, 2,881 bytes. Each row repeats eleven `run_*` module totals;
these are one run's counts and must not be summed across rows. `extract.py`
parses the observed fields and totals directly, checking the cleanup verdicts.
All rows were intact; no console-fragment repair or inferred cells were needed.

## What ran

The existing native diagnostic kernel image was read in place using KVM,
four vCPUs, `-cpu host` and 512 MiB. Guest identity was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built October 3 2026 23:25:12 UTC with GCC Ubuntu
`13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. The module and static C++17 client
were built with host GCC/G++ 13.3.0 of the same package; QEMU was 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`). `commands.json` records the invocation;
`compiler-qemu.txt.gz` retains actual tool version output. The successful
`make -s` build log decompresses to an empty stream.

This reuses the previous prototype's bounded 64-byte ring/linear objects,
distinct operations and embedded wait queues. Task names select creation
only. The child reader has the opposite task selector, but its installed
file retains the creator's operations and object. This is a diagnostic
selector, not an implemented per-process kernel view.

Each single-threaded parent creates one object and forks. Child closes its
writer and starts a reader thread; child main waits on a separate command
pipe. Parent closes its reader alias in half the cases. Before triggering
exit, it observes one read entry, one active read body, one waiter, an active
wait queue and `/proc/<reader-tid>/stat` state `S`. No object data is written.
Then child main calls `exit_group(17)`, or parent sends `SIGKILL`. Parent reaps
the child, inspects the object through its writer, checks that the reader's
report pipe contains no user-space read completion, closes any retained
reader alias, and inspects final reader release before closing the writer.
There are three repeats of each layout/exit/alias combination.

## Measured result

All 24 cases recorded one interrupted wait with internal return `-512`
(`-ERESTARTSYS`), no second read entry, and zero active bodies, waiters or
registered wait entries after reap. Wait statuses were 4352 (`17 << 8`)
for the twelve group exits and 9 for the twelve `SIGKILL` cases. Every report
pipe reached EOF without a read-result report. In twelve cases without a
parent alias, final reader release had occurred by inspection after reap.
In twelve alias controls, reader-file presence remained one after reap and
became zero after parent close. The final reader release callback recorded
zero active bodies, waiters and wait-queue entries in all cases.

| Object | Exit | Parent alias | Trigger to reap, ms | Alias close, us |
|---|---|---|---:|---:|
| Ring | exit_group | absent | 0.691–3.639 | not called |
| Ring | exit_group | retained | 0.569–0.988 | 1.750–2.180 |
| Ring | SIGKILL | absent | 0.303–1.008 | not called |
| Ring | SIGKILL | retained | 0.383–0.612 | 1.660–3.940 |
| Linear | exit_group | absent | 0.493–0.959 | not called |
| Linear | exit_group | retained | 0.391–0.573 | 1.690–1.870 |
| Linear | SIGKILL | absent | 0.403–0.611 | not called |
| Linear | SIGKILL | retained | 0.262–0.320 | 1.870–2.190 |

Times use guest `CLOCK_MONOTONIC`. Trigger to reap includes command delivery
or `kill`, scheduling, both threads' exit, file cleanup and `waitpid` return;
it is not an isolated wait-removal or switching latency. Alias close measures
the close call, with reader release observed by the following ioctl. Case 0's
3.639 ms and case 10's 3.940 us remain in the extract; their causes were not
measured. `statistics.json.gz` retains the derived ranges.

Module totals: created=24, freed=24, live=0, wrong_layout=0, reads=0,
writes=0, sleeping_reads=0, entries=24, interrupted_waits=24,
reader_releases=24, dirty_releases=0. `reads` and `sleeping_reads` count only
successful data/EOF returns, so their zeros do not mean no read slept.
The active-body counter is decremented just before C return and by itself
does not prove a stack frame has returned. Final file release, successful
reaping and native VFS lifetime rules provide the additional cleanup evidence.

Guest selected `kvm-clock` and reported a clock-watchdog remote CPU 1 read
timeout before module loading. The ordinary out-of-tree module taint appeared.
There was no `WARNING:`, Oops, kernel BUG or probe failure; client and shell
reported success, and module unload succeeded. No causal link between the
clock diagnostic and timing outliers was measured.

## What it establishes and its limits

In this setup fatal exit unwinds the interruptible wait without restarting the
read or delivering a user-space completion. The parent writer keeps the object
allocated during inspection. `readers` counts whether the reader endpoint's
final release has run, not descriptors or all kernel references. An alias
retains that endpoint file even after its original process has exited; closing
the final writer subsequently freed every allocation.

Native `.owner` references keep the module mapped throughout. This does not
measure compiled-component code reclamation, admission, migration, a complete
Linux pipe implementation or uninterruptible sleeps, and does not prove global
quiescence. No eBPF was executed. Raw console, build log, summary, versions and
derived statistics remain compressed and untracked; temporary module builds,
client and initramfs were removed. No canonical IR/BTF/image was copied and no
whole-image batch ran.
