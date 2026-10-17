# One reader file retains two entered calls after queued owners disappear

The real KVM execution is
[`results/px1-scm-rights-cycle-two-readers-20261010a/`](../../../../../results/px1-scm-rights-cycle-two-readers-20261010a).
The adjacent [CSV](measurements.csv) has 32 cases, 89 columns and 10,296 bytes
with LF line endings. Fifteen repeated `run_*` columns record the single
object summary and collector summary; do not sum them. The extractor checks
the complete console, matrix, intermediate lifetimes, read results and final
counts. All rows are intact; no console repair was needed.

The runner built only this native C module and static C++17 client, then used
the existing image in QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`), KVM,
four vCPUs and 512 MiB memory. The guest identifies Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, `SMP PREEMPT_DYNAMIC`, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Recorded host
GCC/G++ are 13.3.0 and host ld is 2.42. No kernel source change, eBPF
execution, verifier admission or component replacement was involved.

Each case creates a native ring object and a linear object with separate
reader/writer files and distinct file operations. Task comm selects only
creation. Two Unix datagram receivers each queue the other receiver file
and one reader using `SCM_RIGHTS`, creating a socket cycle with two reader
leaves. Two worker threads sharing the controller's descriptor table enter
32-byte reads through the same selected reader descriptor. Both use the
opposite task creation selector. The controller observes two distinct task
IDs in state `S` via `/proc/<tid>/stat`, two method entries, active bodies
and waiters, plus a nonempty wait queue. `registered` is a Boolean queue
presence observation, not a count of entries.

Both source reader descriptors close with `EBADF` checks; both senders close.
There are no duplicated reader descriptors. Companion writers retain their
object allocations for inspection and wakeup, but reference no reader
endpoint files. Reader presence records final reader-file release, not the
numeric kernel reference count: it remains 1 with two entered calls.
Control and writer files also pin native module code, so the setup does not
isolate the entered calls' module references.

The matrix is two layout assignments, two selected readers, two last
receivers, two first finish methods and two cases per method: 32 cases,
64 objects and 64 entered reads. Data-first cases repeat the same action;
signal-first cases target worker 0 and worker 1 in turn. No entry or wake
order is assumed for data-first cases.

With one external receiver descriptor left, creating and closing an unrelated
empty Unix socket pair requests collection through ordinary socket release.
The client waits for an observed collector return and holds the root for
30.102–30.225 ms. Both readers stay present; the selected reader has two
active bodies and waiters, while the peer has no entries or activity. Rooted
intervals contain 47 collector returns. Request syscalls take
8.760–60.560 µs; subsequent return-counter waits take 0.720 µs–38.432 ms.
The longest return wait is case 2 and is retained without assigning a cause.

The module's native return probe on `unix_gc` records `ktime_get_ns` at entry,
then elapsed time and a finished counter in its return handler.
Instrumentation adds overhead and can affect scheduling. Body time includes
preemption, rather than only CPU work. Counter visibility does not prove
that the handler or entire native frame has departed. Probe unregistration
during unload handles probe-instance teardown.

The last external receiver close takes 0.910–4.320 µs. Another empty socket
pair creation and close requests collection, taking 29.410–217.570 µs.
Polling first reads collector counters, then both reader objects, using
nominal 100 µs sleeps and a one-second timeout. All 32 cases observe the
inactive peer reader absent within 1.420–7.075 ms of request start. The
selected reader still has two entries, active bodies and waiters with a
nonempty queue, and neither worker has returned.

| Entered layout | First finish | Cases | Request to peer release observed | Instrumented collector body | Hold after first return | First wake to return | Second wake to return |
|---|---|---:|---|---|---|---|---|
| Ring | Data | 8 | 1.494–2.968 ms | 9.370–22.200 µs | 30.125–30.259 ms | 75.410–110.420 µs | 78.680–195.220 µs |
| Ring | Signal | 8 | 1.744–7.075 ms | 8.320–18.110 µs | 30.125–30.235 ms | 98.670–201.780 µs | 103.970–225.780 µs |
| Linear | Data | 8 | 1.420–2.974 ms | 10.240–77.670 µs | 30.121–30.197 ms | 66.590–163.760 µs | 76.860–140.810 µs |
| Linear | Signal | 8 | 1.435–2.129 ms | 10.860–46.850 µs | 30.114–30.325 ms | 102.000–186.440 µs | 87.920–210.200 µs |

`collect_observed_ns` includes socket creation, closes, workqueue scheduling,
final file cleanup, inspection and 7–37 poll sleeps. It is an observation
interval, not exact collection execution time. Each collection interval
observes one collector return, so its total and last body times agree.
Every case reads a newer finished counter before a subsequent inspection
still finds the peer reader present. This repeats the separation between
collector counter visibility and final file-release completion. The later
return-counter check takes 0.370–0.580 µs because a return was already seen.
Case 30's 7.075 ms release observation and case 13's 77.670 µs collector body
are retained without assigning individual causes.

After peer release, another 30.112–30.407 ms hold leaves both selected calls
waiting. First finish method 0 writes exactly one tagged 32-byte payload.
The object lock protects consumption; one worker returns all 32 bytes and
the other resumes waiting on the empty object. Worker 0 wins eight cases
and worker 1 wins eight. These outcomes do not establish fairness or entry
order. First finish method 1 sends `SIGUSR1` to the chosen worker with a
handler installed without `SA_RESTART`. The targeted attempt alone returns
-1 with userspace `errno=EINTR` (4), and the module records
`-ERESTARTSYS` (-512). Its sibling remains asleep.

The controller joins the first worker and observes the remaining task asleep.
Every case now has reader presence 1, two entries, one active body and
waiter, and a nonempty wait queue. Signal-first cases have one interrupted
wait; data-first cases have none. The remaining worker stays incomplete
through a 30.114–30.325 ms hold. A second, distinct 32-byte payload completes
that worker in every case. Across 16 data-first and 16 signal-first cases,
48 successful reads validate 1,536 bytes with zero bad bytes or wrong-layout
accesses. The selected object has exactly two entries, so neither attempt
was replayed. The 16 interrupted reads are not included in successful-read
or successful-sleep counters.

First wake to user return takes 66.590–163.760 µs for data and
98.670–201.780 µs for signals; second data wake to return takes
76.860–225.780 µs. These include wakeup and scheduling, not pure method or
component-switch costs. First-returning read durations are 62.168–389.132 ms;
second-returning durations are 92.381–135.553 ms. Each starts before that
worker's own syscall, so it includes delays before method entry and holds.
The workers' start times differ: these durations need not increase with
return order. Case 18's 389.132 ms first duration and case 26's 135.553 ms
second duration remain in the CSV without a timing-cause claim.

After the second user return and join, both reader files are absent, no data
remains and no active body or registered wait remains. Final release
snapshots contain no active bodies or registered waits. Closing writers
frees all allocations. Active counters decrement before C return; zero
alone does not prove native frame quiescence. This setup ignores file
position and tests bounded pipe-like object methods, not the full Linux
pipe contract.

The local source supports the lifetime distinction.
[`ksys_read` in `kernel/fs/read_write.c`](../../../../../kernel/fs/read_write.c)
selects a file for each attempt. [`__fget_light` in `kernel/fs/file.c`](../../../../../kernel/fs/file.c)
takes a reference when the descriptor table is shared. Both entered reads
therefore retain the same file independently after its descriptor closes.
[`unix_add_edges` and `unix_vertex_dead` in `kernel/net/unix/garbage.c`](../../../../../kernel/net/unix/garbage.c)
represent passed Unix sockets and their external roots; these entered
non-socket reads do not root the cycle. Purging the dead packets drops
queued references without joining either call. The peer reader's release
shows cleanup of its queued ownership; socket allocations are not counted.
[`fput` in `kernel/fs/file_table.c`](../../../../../kernel/fs/file_table.c) can
defer final file release separately; that worker was not instrumented.

The object summary is `created=64 freed=64 live=0 wrong_layout=0 reads=48
writes=48 sleeping_reads=48 entries=64 interrupted_waits=16 reader_releases=64
dirty_releases=0`. The module observes `started=79 finished=79 total_ns=636410
missed=0`, accounted for by 47 rooted and 32 collection-interval returns.
Client and shell report success and module unload completes. This bounded
control covers two entered calls on one reader in a two-socket cycle. It
does not prove arbitrary invocation counts, eventual wakeup, cancellation
or restart migration, or safe replacement of compiled code. Diagnostic
per-call counters do not prescribe product per-call accounting.

The guest selects `kvm-clock` and reports normal out-of-tree module taint.
There is no client failure, `WARNING`, `Oops` or kernel BUG. Raw contains
compressed console, successful build output, filtered summary, tool versions,
derived ranges and `commands.json`. Raw remains untracked; temporary builds
were removed. Existing image read in place; no whole-image batch ran.
