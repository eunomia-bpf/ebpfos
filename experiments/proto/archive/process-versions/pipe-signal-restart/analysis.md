# Analysis of signal interruption and read-method re-entry

Raw: [`results/px1-pipe-signal-restart-20261010a/`](../../../../../results/px1-pipe-signal-restart-20261010a).
The adjacent [measurements.csv](measurements.csv) contains all 24 cases,
36 columns and 3,202 bytes. Nine `run_*` columns repeat module-wide totals
on each row; do not sum them across cases. This analysis and CSV are the
committed record for that run. `commands.json` records build/KVM invocations.
Successful silent Kbuild and static C++ build emitted an empty `build.log.gz`.
Host versions are in `compiler-qemu.txt.gz`, derived ranges in
`statistics.json.gz` and the runner summary in `summary.txt.gz`. Raw remains
compressed and untracked; none was deleted.

## Execution and setup

The existing small-probe runner built the native kernel module and static
C++ client, loaded the module, ran the client and unloaded the module in real
KVM: four vCPUs, 512 MB, `-enable-kvm -cpu host`. It read the existing image
in place. Guest identity was Linux `7.1.8-00269-gb809cfaaf37b-dirty`,
#63 SMP PREEMPT_DYNAMIC, built Sat Oct 3 23:25:12 UTC 2026 with GCC 13.3.0
(`13.3.0-6ubuntu2~24.04.1`) and GNU ld 2.42. Host GCC/G++ were 13.3.0;
QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). No eBPF program was compiled,
admitted or executed. No product or kernel-source change was made.

The module is a diagnostic extension of
[the sleeping-pipe prototype](../sleeping-pipe-views/README.md). It creates two
anonymous endpoint files sharing one 64-byte queue. Ring and linear objects
have distinct private layouts and file operations. Task names select creation
only: `px1-a` creates ring objects; the other test name creates linear objects.
Installed file operations, private pointers, locks and wait queues remain
bound to the created object. Anonymous file module-owner references retain
native code through endpoint lifetimes.

A read locks the object, returns available bytes/EOF, or unlocks and waits
interruptibly for bytes or no writers. This extension counts every nonzero
read entry, interrupted wait return and successfully completed sleeping read.
Each object also records entries, interruptions and the last internal wait
error. Waiter accounting decrements after the wait macro returns, before
propagating its error.

Run six cases for each combination of original layout and `SA_RESTART` flag:

1. Create old endpoints, fork a child, close the child's inherited writer and
   the parent's reader. Child adopts the opposite task name, installs a
   `SIGUSR1` handler with the selected restart flag and reads the old object.
   Parent waits for one registered object waiter and child state S from proc.
2. While that old read sleeps, parent changes its creation selector, creates
   an object in the opposite view, compares a 32-byte roundtrip and closes it.
   It then sends exactly one `SIGUSR1` to the child.
3. The handler sets an observed-signal flag and sends a monotonic timestamp
   through a separate ordinary Linux acknowledgement pipe. It uses only clock
   and write operations and preserves errno. Without `SA_RESTART`, the child
   reports `read == -1, errno == EINTR` and waits on a controller gate before
   retrying. Parent inspects the old object with no reader waiter, then opens
   that gate. With `SA_RESTART`, no explicit retry is issued by the client.
4. Wait until the old object has two method entries, one interrupted wait and
   one registered sleeping waiter. Observe no data-return report for a nominal
   30 ms, then write the 32-byte payload. Child compares bytes and reports its
   old binding. Observe its third method entry sleeping for EOF, close the
   final writer, receive EOF, close endpoints and join the child.

Acknowledgement/report/gate pipes coordinate the experiment; their operations
are not the two object implementations studied. The child cannot receive data
before the parent has inspected restart/retry state. In the unrestarted cases,
the explicit retry gate makes the zero-waiter inspection independent of the
child's retry scheduling. Readiness observations sample queue state and task
state; they are not a universal scheduler proof.

## Observed results

| Policy | Cases | Internal first-wait error | Userspace EINTR | Entries at signal inspection | Waiters at signal inspection | Entries at data / EOF waits |
|---|---:|---|---:|---:|---:|---|
| No SA_RESTART | 12 | -512, ERESTARTSYS | 12 | 1 | 0, queue empty | 2 / 3 |
| SA_RESTART | 12 | -512, ERESTARTSYS | 0 | 2 | 1, registered | 2 / 3 |

The internal error was observed, not inferred from the flag. Every case began
with one method entry and no prior interruption. Unrestarted reads reported
`EINTR` after the handler; parent observed both waiter count and registered-list
status zero while retry was held. Explicit retry entered again and installed
one new waiter. Restarted reads also entered the method twice, but no userspace
interruption report was produced. At the re-entry observation their waiter count
and registered-list status were one, with exactly one recorded interrupted wait.

Every old reader retained its original view in the child using the opposite
selector. Parent's new objects selected the opposite layout. All 24 old payload
reads returned 32 matching bytes; all 24 fresh-object transfers also matched,
for 1,536 compared bytes. All 24 subsequent old reads returned zero for EOF,
and all children exited zero. No data-return report appeared during the quiet
observations, 30.116–31.355 ms across all cases.

Module unload reported 48 created and 48 freed objects, zero live objects and
zero wrong-layout accesses. It recorded 96 nonzero read entries: 24 interrupted
first entries, 24 data entries (automatic restart or explicit retry), 24 EOF
entries and 24 fresh-object reads. There were 24 interrupted waits, 72 successful
reads, 48 writes and 48 successful reads that had waited. The interrupted
attempts are excluded from the successful-read/sleeping-read totals.
The guest recorded `PX1_CLIENT cases=24 status=pass` and `PX1_EXIT=0`; module
unload succeeded with no WARNING, Oops or kernel BUG. All console rows were
intact; no parsing repair was needed.

## Timings and interpretation

| Original layout / policy | Signal to handler, us | Signal to userspace EINTR, us | Signal to observed re-wait, us | Write to data-read return, us | Last close to EOF return, us |
|---|---|---|---|---|---|
| Ring / no restart | 48.880–364.290 | 70.320–506.690 | 1,231.560–1,963.670 | 74.020–137.560 | 28.200–88.640 |
| Ring / restart | 66.270–145.700 | No EINTR | 140.150–339.800 | 110.870–261.190 | 44.080–191.420 |
| Linear / no restart | 69.430–186.090 | 98.420–211.040 | 1,389.450–2,821.320 | 84.730–161.100 | 42.880–141.940 |
| Linear / restart | 63.300–109.710 | No EINTR | 125.920–442.010 | 81.980–1,140.110 | 34.690–650.970 |

Signal intervals start before `kill`; handler and EINTR endpoints are child
clock readings. Observed re-wait ends after parent ioctl/proc sampling. It
includes report/gate coordination in unrestarted cases and 1 ms retry sleeps
when necessary; this is not a pure restart-overhead comparison. Data and EOF
intervals start before parent write/close and end just after child read returns;
receiving the report occurs later and is excluded. All intervals include syscall,
scheduling and clock overhead. No switch latency, ordinary-call cost or bound
is claimed.

The slowest data latency is case 23, 1,140.110 us; the slowest EOF latency is
case 21, 650.970 us. Both are retained. The guest selected kvm-clock and reported
no clocksource instability/watchdog timeout in this run. The out-of-tree module
taint remains in raw; no cause for timing variation is established.

CSV `restart` is the selected signal-action flag. `signal_count` is the client's
one-handler-observed flag (one signal was sent), not a general multiple-signal
counter. `signal_to_interrupt_ns` is zero when no userspace EINTR occurred,
not a zero-time kernel interruption. `after_signal_*` measures the held,
unrestarted state or the automatically re-entered state, respectively.
`data_entries` is the entry count while waiting for payload; `eof_entries` is
sampled before final close. Counts cover method entry/body instrumentation;
they are not global code-quiescence evidence. Kernel error -512 corresponds
to the inspected Linux `ERESTARTSYS` definition.

## Mechanism and lesson

The inspected [wait implementation](../../../../../kernel/kernel/sched/wait.c)
`prepare_to_wait_event` removes its wait-list entry when a signal is pending
and returns `-ERESTARTSYS`. The
[wait macro](../../../../../kernel/include/linux/wait.h) propagates that error; this
prototype decrements its waiter counter and returns the internal error from
the read method. The observed zero-waiter unrestarted inspection confirms
cleanup before the client is allowed to retry.

In the inspected [x86 signal path](../../../../../kernel/arch/x86/kernel/signal.c),
`-ERESTARTSYS` becomes `-EINTR` without `SA_RESTART`; with it, the syscall number
is restored and the syscall instruction is retried after the handler. The
method-entry counts and captured internal error demonstrate that the first
kernel read attempt returned and a new entry occurred. Restart did not mean
keeping the original sleeping callback frame alive. Here the numeric fd was
unchanged, so lookup still reached the old endpoint's file operations/layout
regardless of the task's creation selector. No handler closed or rebound that fd.

A compiler/runtime must preserve both outcomes. Unconditionally restarting an
interrupted component entry would erase user-visible EINTR in the no-restart
case. Conversely, treating the abandoned old wait as a permanent live frame
would overstate its lifetime when Linux actually unwinds and re-enters. Keep
object/file lifetime and restart policy distinct from kernel invocation lifetime.
This diagnostic preserves native file references and code mappings until all
endpoints close; it does not implement replacement while a signal executes.

The bounded device is not unmodified `fs/pipe.c`, a full POSIX pipe, a complete
signal/restart matrix, a partial-I/O test, a restarted fd-rebinding test, a BTF
migration or an eBPF retirement proof. No ordinary-pipe differential run was
executed. Other error codes/restart blocks and signal action combinations were
not explored. Native creation-selector changes affect new objects only.

The [extractor](extract.py) checks observed markers, exact row fields/order,
layout/flag policies, waiter cleanup/re-entry counts, payload verdicts and module
totals before writing LF CSV. CSV size, links, compressed streams, recorded tool
versions and temporary build cleanup were checked. No canonical IR, BTF or image
was copied and no whole-image batch ran.
