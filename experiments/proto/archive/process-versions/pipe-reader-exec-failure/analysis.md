# Failed exec and an already sleeping read

Raw is [`results/px1-pipe-reader-exec-failure-20261010a/`](../../../../../results/px1-pipe-reader-exec-failure-20261010a).
The complete `console.log.gz` supplies the [adjacent CSV](measurements.csv):
24 cases, 61 columns, 4,859 bytes. Each row repeats eleven `run_*` module totals;
these describe one run and must not be summed across rows. `extract.py` parses
observed fields and totals and checks the error, wait, descriptor and payload
verdicts.

## What ran

The existing native diagnostic kernel image was read in place using KVM,
four vCPUs, `-cpu host` and 512 MiB. Guest identity was Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built October 3 2026 23:25:12 UTC with GCC Ubuntu
`13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ were 13.3.0 of the same
package; QEMU was 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`). The module uses the
existing kernel build; client is static C++17. `commands.json` records the
invocation and `compiler-qemu.txt.gz` retains actual tool output. The successful
`make -s` build log decompresses to an empty stream.

The module reuses the preceding exec prototype's bounded 64-byte ring/linear
objects, distinct layouts and methods, wait diagnostics and reader-release
observations. Task names select creation only; they are diagnostic selectors,
not implemented kernel views. The client creates a 34-byte executable text file
without a recognized binary format or script interpreter line. It verifies a
second pathname is absent. Literal `execve` is used, with no shell fallback.

Each single-threaded parent creates one object and forks. Child closes its
writer/control descriptors, sets the reader's `FD_CLOEXEC` policy, and starts a
reader thread. Child main and worker use the opposite creation selector. Parent
closes its reader alias and keeps the writer for inspection. Before triggering
exec, parent observes one read entry, one active read body, one waiter, an
active wait queue and `/proc/<reader-tid>/stat` state `S`.

Child main reports the actual failed exec return, captured errno, elapsed time,
reader flag and object identity. Parent observes the original thread still
asleep with unchanged entry/wait state, checks no completion arrives for 30 ms,
then writes 32 tagged bytes. The original worker reads and compares them;
child main joins that worker and reports the still-open descriptor. Parent
inspects the object, allows reader close, checks final release, allows child
exit, reaps it, and closes the writer. Three repeats cover each layout/error/
flag combination. The executable fixture is removed before client exit.

## Measured result

All 24 cases passed. Twelve exec calls returned -1/errno 2 (`ENOENT`); twelve
returned -1/errno 8 (`ENOEXEC`). `F_GETFD` retained its original value (0 or
`FD_CLOEXEC`) both immediately after failure and after joining the reader.
All object identities stayed on their creator's layout despite the opposite
task selector. After failure and the quiet interval, all objects still had
one entry, one active read body and one registered waiter, with zero interrupted
waits. Each original reader TID subsequently returned 32 matching bytes through
the first read entry. All 768 transferred bytes were compared without mismatch.

After join, every reader file was still present with zero active bodies,
waiters or wait-queue entries. Explicit reader close then released it, with
clean wait state recorded by the release callback. Child exit statuses and
extra-report byte counts were zero. All allocations were freed after writer
close and the module unloaded.

| Object | Failure | Close-on-exec | Exec call, us | Write to read return, us |
|---|---|---|---:|---:|
| Ring | ENOENT | cleared | 12.460–14.580 | 103.180–122.570 |
| Ring | ENOENT | set | 12.680–15.160 | 53.990–104.780 |
| Ring | ENOEXEC | cleared | 50.100–97.370 | 75.370–86.250 |
| Ring | ENOEXEC | set | 35.870–41.070 | 61.350–110.410 |
| Linear | ENOENT | cleared | 6.410–8.930 | 93.170–206.170 |
| Linear | ENOENT | set | 11.800–27.300 | 51.160–185.230 |
| Linear | ENOEXEC | cleared | 37.540–54.220 | 63.260–88.450 |
| Linear | ENOEXEC | set | 41.860–56.940 | 62.190–107.630 |

Times use guest `CLOCK_MONOTONIC`. Exec-call times include the libc/system call
and immediate errno capture. Trigger-to-failure-report times include command
delivery, exec, descriptor checks and ioctl before the report timestamp; these
took 64.210–221.590 us. They are not component switching or retirement times.
Write-to-return includes the write and wakeup. Complete original read calls
took 30.417–32.321 ms, including the imposed 30 ms quiet check and coordination.
Quiet checks took 30.114–31.613 ms; reader close took 3.790–10.610 us.
Outliers remain in the CSV, including case 6's 97.370 us exec call and
221.590 us report interval, and the largest quiet/read durations in the linear
ENOENT/close-on-exec group. Their causes were not measured.
`statistics.json.gz` retains the derived group ranges.

Module totals: created=24, freed=24, live=0, wrong_layout=0, reads=24,
writes=24, sleeping_reads=24, entries=24, interrupted_waits=0,
reader_releases=24, dirty_releases=0. Successful data/EOF returns are counted
in `reads`; all these returns were data reads. Client and shell reported
success; no `WARNING:`, Oops, kernel BUG or probe failure appeared.

## Console extraction and limits

Guest selected `kvm-clock`. A mouse-registration message split row 2 after
`payload_bad=`; a clock-watchdog remote CPU 2 timeout split row 12 inside
`still_waiters`; and a three-line TSC instability diagnostic (CPU0 skew versus
CPU3) split row 22's `final_readers` token. The extractor removes only those
three observed message shapes in a parsing view, joining the existing fragments.
Their removal counts were [1, 1, 1]; no cells are filled from expected values.
The complete compressed console retains all messages. The runner's filtered
summary loses those continuations, so it is not the CSV input. The ordinary
out-of-tree module taint also appeared. No causal link between the clock
diagnostics and timing outliers was measured.

The selected failures precede exec's committed sibling termination and
close-on-exec steps in the native source. The result establishes persistence
of this call, descriptor and object, not rollback of every possible exec effect.
Other failures, particularly after exec's point of no return, remain outside
this result. The active-body counter is decremented just before C return and
is not by itself a stack-quiescence proof; actual user-space completion and
thread join provide further evidence here. Parent's writer keeps the allocation
alive throughout inspection. Reader presence counts endpoint final release,
not descriptor count or all kernel references. Native `.owner` references
keep the module mapped.

This bounded native diagnostic executes no eBPF, replaces no code and does not
establish global quiescence or complete Linux pipe behavior. Raw console,
summary, build log, tool versions and statistics remain compressed and
untracked. Temporary module build, client and initramfs were removed.
No canonical IR/BTF/image was copied and no whole-image batch ran.
