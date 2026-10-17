# Analysis of descriptor replacement inside a restartable signal handler

Raw: [`results/px1-pipe-restart-fd-rebind-20261010a/`](../../../../../results/px1-pipe-restart-fd-rebind-20261010a).
The adjacent [measurements.csv](measurements.csv) contains all 24 cases,
43 columns and 3,818 bytes. Nine `run_*` columns repeat module-wide totals
on every row; do not sum those columns across rows. This analysis and CSV
are the committed record for this run. `commands.json` records the build/KVM
invocations. Successful silent Kbuild and static C++ build emitted an empty
`build.log.gz`. Host versions are in `compiler-qemu.txt.gz`, derived ranges
in `statistics.json.gz` and the runner's filtered summary in `summary.txt.gz`.
Raw remains compressed and untracked; none was deleted.

## Execution and setup

The existing small-probe runner built the native module and static C++ client,
loaded the module, ran the client and unloaded the module in real KVM using
four vCPUs, 512 MB and `-enable-kvm -cpu host`. It read the existing image in
place. Guest identity was Linux `7.1.8-00269-gb809cfaaf37b-dirty`,
#63 SMP PREEMPT_DYNAMIC, built Sat Oct 3 23:25:12 UTC 2026 with GCC 13.3.0
(`13.3.0-6ubuntu2~24.04.1`) and GNU ld 2.42. Host GCC/G++ were 13.3.0;
QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). No eBPF compilation, stock
verifier admission or compiled runtime was executed. No product or kernel
source changed.

The module retains the bounded device and read-entry/interruption observations
from [the preceding prototype](../pipe-signal-restart/README.md). Each pair of
anonymous endpoint files shares a 64-byte queue. Ring and linear objects have
distinct private layouts and operations, each with its own mutex and wait
queue. Task names select creation only; installed file operations/private data
select subsequent calls. The module records nonzero read entries, interrupted
waits, successful reads/writes and final object counts. File/module references
keep storage and native code alive through endpoint lifetimes.

For each original layout, run six unchanged-fd controls and six replacements:

1. Create the old object, change the parent's creation selector, and create
   the opposite-layout replacement. Both exist before fork so the child can
   inherit both reader fds. Child closes both inherited writers, uses the
   opposite creation selector, installs `SIGUSR1` with `SA_RESTART`, and calls
   `read` on the original reader fd.
2. Parent observes the original object's registered waiter, one read entry,
   no interruption and child proc state S. Send exactly one signal. The handler
   either leaves the fd untouched or calls `dup2(replacement_reader, old_reader)`
   and acknowledges its return/timing through an ordinary report pipe. It
   preserves errno and uses only clock, dup2 and write operations.
3. Observe the selected object waiting after restart. Inspect both objects'
   entry/interruption/waiter counts. Write 32 bytes to the unselected object,
   then observe the data-report pipe for a nominal 30 ms without a report.
4. Write distinct 32-byte data to the selected object. Child compares every
   byte, reports the binding reached through the original numeric fd and then
   reads that fd again for EOF. Observe its EOF waiter. Close the unselected
   writer first and observe another nominal 30 ms without EOF. Close the selected
   writer, receive EOF and join the child.
5. Drain and compare the unselected object's retained 32 bytes. Check both
   wait queues are empty, close parent reader aliases, and proceed to the next
   case. Module unload follows all cases.

The parent retains both original reader files through the test, so handler
replacement cannot destroy the objects needed for inspection/draining. The
handler does not modify the parent's fd table after fork. No object is freed
on the strength of the syscall being interrupted, and no code is reclaimed
while endpoints remain. Ordinary acknowledgement/report pipes are coordination,
not the objects being compared. Queue/proc observations are bounded samples,
not a proof against every scheduler transition.

## Observed results

| Policy | Cases | Old entries / interrupted waits / waiters after signal | Replacement entries / waiters | Read binding after restart |
|---|---:|---|---|---|
| Unchanged fd | 12 | 2 / 1 / 1 | 0 / 0 | Original layout |
| Handler dup2 | 12 | 1 / 1 / 0 | 1 / 1 | Opposite layout |

Every original interrupted wait recorded `-512`, the Linux `ERESTARTSYS`
value. The original numeric reader fd was 4 in all cases, and replacement
reader fd was 6. Handler `dup2` returned 4 in all 12 replacement cases with
no error. There was no explicit user retry: both policies used `SA_RESTART`.

Replacement cases left the original object's interrupted entry unwound and
wait queue empty. The automatically restarted read entered the replacement
object once; its interruption count stayed zero. Unchanged controls entered
the original object twice and reinstalled its waiter, leaving the other object
unentered until the parent's final drain. The child creation selector was the
opposite view throughout both policies; selector alone did not determine the
unchanged control's binding.

Unselected bytes were queued before selected bytes in every case. They did not
complete the read during 30.089–30.318 ms observations and all remained intact
for the later parent drain. Closing the unselected writer also did not return
EOF during 30.113–30.313 ms observations. Selected writes returned 32 matching
bytes and final selected-writer closes returned zero for EOF in all 24 cases.
All 24 retained-payload drains also matched, for 1,536 bytes compared across
48 transfers. Every child exited zero. Final object waiters and registered-list
status were zero (both checked by the client).

Module unload reported 48 created/freed objects, zero live objects and zero
wrong-layout accesses. It recorded 96 read entries: 24 interrupted original
attempts, 24 restarted data attempts, 24 EOF reads and 24 parent drains.
There were 24 interrupted waits, 72 successful reads, 48 writes and 48
successful reads that had waited. Interrupted attempts are excluded from the
successful-read/sleeping-read totals. The guest recorded
`PX1_CLIENT cases=24 status=pass` and `PX1_EXIT=0`; module unload succeeded
with no WARNING, Oops or kernel BUG.

## Timings and raw extraction

| Original layout / policy | Handler dup2 interval, us | Signal to observed re-wait, us | Selected write to read return, us | Selected last close to EOF, us |
|---|---|---|---|---|
| Ring / unchanged | Not called | 94.820–176.280 | 58.830–100.180 | 21.750–102.020 |
| Ring / replace | 1.430–2.090 | 116.970–175.280 | 72.060–259.590 | 83.500–219.670 |
| Linear / unchanged | Not called | 111.470–152.180 | 71.000–194.430 | 71.010–183.920 |
| Linear / replace | 1.690–2.740 | 123.810–216.440 | 46.490–143.560 | 85.980–130.910 |

Signal-to-handler intervals were 43.300–118.350 us. The dup2 interval includes
clock reads/handler bookkeeping and the syscall, excluding acknowledgement
write. Observed re-wait includes parent sampling and scheduling, with a 1 ms
retry sleep when necessary. Write/close intervals begin before the parent
syscall and end just after child read returns; report reception is excluded.
There is no switch latency bound, ordinary-call overhead comparison or general
performance conclusion. All maxima are retained, including case 9's 259.590 us
data latency and 219.670 us EOF latency.

The guest selected kvm-clock. Near case 22 it reported TSC instability due to
inter-CPU skew, including the CPU3/CPU0 cycle readings and watchdog message.
The out-of-tree module taint is visible. Those diagnostics remain in raw; the
TSC message does not establish kvm-clock failure or a cause for individual
latencies, and timings include ordinary scheduling variation.

The TSC watchdog printk split row 22 after `index=22`. Module-unload summary
printk split row 23 inside `signal_to_handler_ns`. The filtered runner summary
omits the continuation fragments, so it is insufficient for extraction.
The [extractor](extract.py) reads the complete compressed console, parses its
one observed module-summary event, and removes that event and the exact TSC
watchdog line from a parsing view only. This joins the recorded adjacent row
fragments; no value is supplied from an expected result and raw is unchanged.
Other clock messages remain in the parsing view. All 24 complete rows must
then match the exact field order and observed totals before LF CSV is written.

CSV `rebind` is the handler policy. For unchanged controls, `dup_rc=-1` and
`dup_ns=0` mean the operation was not called, not failure or instantaneous dup2.
`old_*_after` and `new_*_after` are sampled after restarted-wait readiness and
before payloads are published. `selected_entries_eof` is the selected object's
entry count before final close: 3 in unchanged controls, 2 after replacement.
`returned_view` comes from the child's ioctl through the original numeric fd
after data return. Counters measure method entries/regions, not global code
quiescence.

## Mechanism and lesson

The inspected [x86 signal path](../../../../../kernel/arch/x86/kernel/signal.c)
arranges syscall instruction retry for `-ERESTARTSYS` with `SA_RESTART`.
The inspected [read syscall](../../../../../kernel/fs/read_write.c) acquires a file
from the numeric fd on each `ksys_read` entry, then invokes that file's read
operations. In the inspected [descriptor implementation](../../../../../kernel/fs/file.c),
`do_dup2` replaces the target fd-table slot with a reference to the source file
and closes its previous file reference. The next syscall entry consequently
looks up a different file even though its fd argument is still 4.

This distinguishes an entered kernel attempt's object binding from one user
`read` invocation spanning a signal handler and automatic retry. Preserving
Linux behavior means resolving the numeric fd again at that source restart
boundary. Artificially pinning the first object across the handler would make
our replacement cases read from the wrong queue/layout and respond to the
wrong writer's EOF. Conversely, each individual entered attempt still uses
its captured file and operations; this run does not test replacing a descriptor
while a kernel attempt remains blocked without interruption.

The bounded device does not implement unmodified `fs/pipe.c`, the full POSIX
pipe/signal/restart contract, a concurrent descriptor-table stress test, partial
I/O, BTF migration, automatic kernel views or actual code replacement/reclamation.
Task names are a diagnostic creation selector. All native module code stays
mapped until all endpoints close; successful final unload is cleanup evidence,
not an eBPF runtime retirement proof. No ordinary-pipe differential run was
executed.

CSV size, syntax, links, compressed streams, recorded tool versions and temporary
build cleanup were checked. No canonical IR, BTF or image was copied; no
whole-image batch ran.
