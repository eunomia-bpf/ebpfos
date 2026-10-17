# Cyclic file owners require scheduled collection and final release

The execution run is
[`results/px1-scm-rights-cycle-collection-20261010b/`](../../../../../results/px1-scm-rights-cycle-collection-20261010b).
Its adjacent [CSV](measurements.csv) contains 32 observed cases, 50 columns,
6,040 bytes and LF line endings. Fifteen repeated `run_*` columns hold the
single object summary and collector summary; do not sum them. The extractor
validates actual complete console fields, case order and counts. All rows
are intact; no console repair is needed.

The preceding [host build](../../../../../results/px1-scm-rights-cycle-collection-20261010a)
failed before KVM launch. Its compressed `build.log.gz` records the C++
client's unused `poll_events` helper rejected by `-Werror=unused-function`.
The helper was removed and the corrected source rebuilt in run b. The adjacent
[build-diagnostic CSV](build-diagnostic.csv), 172 bytes, records that failed
stage, exit status 1 and no guest execution. Both raw directories are retained;
there is no execution claim for run a.

Run b used the existing native kernel image in QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`), KVM, four vCPUs and 512 MiB memory.
The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
`SMP PREEMPT_DYNAMIC`, built October 3 with GCC
`Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Only this native C module
and static C++17 client were built using the recorded host compilers.
No eBPF, verifier admission, component replacement or test-kernel source
change was involved.

Two Unix datagram receivers A and B each queue the other's receiver file and
one separate pipe-like reader: one ring object, one linear object. Their
messages therefore create a socket-file ownership cycle, with a reader owned
by each message. Source reader descriptors close with `EBADF` checks; senders
close. Companion writers remain for inspection. Those writers retain their
object allocations, but not the reader endpoint files. Reader presence records
whether the final reader-file release has run, rather than a numeric reference
count. Control and writers also retain native module code, so this setup does
not isolate queued readers' code pins.

The module registers a native return probe on `unix_gc`, available in this
test kernel. Entry records `ktime_get_ns`; return records elapsed time and
increments completed-call counters. An ioctl exposes starts, returns, total
body elapsed time, most recent body elapsed time and missed instances.
Probe instrumentation adds cost and can affect scheduling; this is not an
uninstrumented performance baseline. Elapsed body time includes preemption
and scheduling, not just CPU execution. Unregistering the return probe during
unload handles probe-instance teardown; counters alone are not asserted to
prove that a native frame has left.

The matrix is two ring/linear assignments, closing A or B last, two policies
and four repeats: 32 cases, 64 objects. The client first closes one receiver
descriptor, leaving the other as an external root. Creating and closing an
unrelated empty Unix socket pair requests collection through the ordinary
socket release path. It waits for at least one observed collector return and
holds the root for 30 ms (30.090–33.715 ms). All rooted controls retain both
readers, with no entries, active bodies, waits, payload bytes or interrupts.
The measured rooted intervals contain 34 collector returns in total; last
body durations are 0.170–4.200 µs.

The last external receiver close takes 2.770–4.290 µs. Both readers are still
present immediately afterwards in all 32 cases. Policy 0 observes for at least
30 ms before requesting collection; policy 1 requests it immediately.

| Policy | Cases | Quiet observation | Readers before request | Collector returns during quiet interval | Trigger start to both releases observed | Instrumented collector body sum per case |
|---|---:|---|---|---:|---|---|
| 0: quiet first | 16 | 30.012–30.576 ms, 116–175 polls | 1 / 1 | 0 | 1.648–5.034 ms | 9.090–1,631.690 µs |
| 1: immediate request | 16 | no requested hold | 1 / 1 | 0 | 1.282–3.786 ms | 7.980–79.910 µs |

No case reports a spontaneous reader release before the collection request.
Quiet monitoring uses reader-info ioctls and nominal 100 µs sleeps; it does
not close other Unix sockets or call a collector flush. A 30 ms observation
with no release establishes that bounded delay, not an infinite leak.

The collection request creates another empty Unix socket pair and closes
both descriptors. `collect_trigger_ns` (33.970–791.770 µs) includes that
creation and both closes. `collect_observed_ns` begins before creation and
ends after inspecting both reader releases. It includes workqueue scheduling,
file cleanup and inspection/poll delay (3–25 polls); it is an upper observation
interval rather than exact collection latency. The one-second bound prevents
a hung diagnostic; every case finishes well within it.

The measured collection intervals contain 33 collector returns. Case 22 has
two, so `collector_last_ns=100` describes its most recent short return, while
`collector_total_ns=13470` sums both bodies. Use the sum when comparing that
case with single-return cases. Case 0's 1,631.690 µs body and 5.034 ms release
observation, and case 24's 33.715 ms rooted hold, are retained without assigning
a timing cause. `collect_return_wait_ns` is a later check that a collector
return was observed; it is not collector execution time.

The local source explains the scheduling trap:
[`unix_vertex_dead` in `kernel/net/unix/garbage.c`](../../../../../kernel/net/unix/garbage.c)
checks socket-file references and ownership edges outside each strongly
connected set. Its worker can discard packets belonging to unreachable
cycles. `unix_schedule_gc` requests work subject to graph state and, for
user-triggered preparation, an in-flight-file threshold.
[`unix_release_sock` in `kernel/net/unix/af_unix.c`](../../../../../kernel/net/unix/af_unix.c)
calls `unix_schedule_gc(NULL)` on actual socket release. Closing an external
descriptor whose socket file remains held inside the cycle only drops that
reference and need not reach socket release. The unrelated empty socket pair
does reach that path. This is consistent with all measured quiet intervals
and subsequent collection; the test does not establish every possible
scheduling trigger in Linux.

Final file release is a separate operation from breaking the socket cycle.
[`fput` / `__fput_deferred` in `kernel/fs/file_table.c`](../../../../../kernel/fs/file_table.c)
can defer the final release; kernel-thread callers use delayed work. This
source behavior helps explain why retirement must observe final release,
but this experiment does not instrument that delayed worker or attribute
individual timing gaps to it. The runtime must account for scheduling
collection and completion of the files' release callbacks.

Final inspections show both readers absent, no entries, active bodies, waits,
interrupts or dirty release snapshots. Closing writers frees all 64 objects.
The object summary is `created=64 freed=64 live=0 wrong_layout=0 reads=0
writes=0 sleeping_reads=0 entries=0 interrupted_waits=0 reader_releases=64
dirty_releases=0`. No reader body ran; zero layout errors do not validate
method dispatch here. The whole module observed `started=69 finished=69
total_ns=2578300 missed=0`; two returns fall outside the reported rooted and
collection intervals. Client and shell report success and module unload
completes. This bounded experiment does not establish behavior for arbitrary
graphs, concurrent descriptor changes, allocations under pressure or replaced
code.

The guest selects `kvm-clock`, reports normal out-of-tree module taint and
a CPU 3 watchdog read timeout. That diagnostic does not split any row. There
is no client failure, `WARNING`, `Oops` or kernel BUG in run b. Raw b contains
compressed console, empty successful build output, filtered summary, actual
tool versions, derived grouped ranges, and `commands.json`. Raw a contains
its compressed failed build output. Both temporary build directories were
removed. The existing image was read in place; no whole-image batch ran.
