# Collection removes queued owners without ending an entered read

The real KVM execution is
[`results/px1-scm-rights-cycle-sleeping-reader-20261010a/`](../../../../../results/px1-scm-rights-cycle-sleeping-reader-20261010a).
The adjacent [CSV](measurements.csv) contains 32 cases, 70 columns and 8,089
bytes with LF line endings. Fifteen repeated `run_*` columns record the one
object summary and collector summary; do not sum them. The extractor checks
the complete console, case matrix, read results and final release counts.
A clocksource watchdog diagnostic split row 15 between `r` and
`ead_elapsed_ns=90402440`. It joins only that exact diagnostic boundary in
the parsing view. The compressed console remains unchanged, including the
diagnostic and both fragments. No data value was inferred or replaced.

The runner built only this native C module and static C++17 client, then used
the existing image in QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`), KVM,
four vCPUs and 512 MiB memory. The guest identifies Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, `SMP PREEMPT_DYNAMIC`, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Recorded host
GCC/G++ are 13.3.0 and host ld is 2.42. No test-kernel source change, eBPF
execution, verifier admission or component replacement was involved.

Each case creates two native objects with separate reader and writer files:
one ring layout, one linear layout, each with its own file operations.
Task comm selects only creation. Each of two Unix datagram receivers queues
the other receiver file and one reader through `SCM_RIGHTS`. Before closing
source descriptors, a worker sharing the controller's descriptor table
enters a 32-byte read on the selected empty object. The worker uses the
opposite task creation selector. The controller waits for one entry, active
body, waiter and registered wait, plus sleeping state `S` in the worker's
`/proc/<tid>/stat`. It then closes both source readers with `EBADF` checks
and closes both senders. There is no duplicated reader descriptor.

The matrix is two layout assignments, two selected-reader choices, two
last-receiver choices, two finish methods and two repeats: 32 cases and
64 objects. Companion writers remain for inspection and wakeup; they retain
allocations but do not reference reader endpoint files. Reader presence
means final reader-file release has not run, rather than a numeric reference
count. Writer and control files also pin the native module, so the setup
does not isolate the entered reader's code pin.

With one external receiver descriptor retained, the client creates and
closes an unrelated empty Unix socket pair to request collection through
ordinary socket release. It waits for an observed collector return, then
holds the root for 30.098–30.545 ms. Both readers remain present: the selected
reader has one entry, active body and registered waiter; the other has no
entries or activity. The worker has not returned. These rooted intervals
contain 40 collector returns. Request syscalls take 6.870–1,837.830 µs;
the subsequent return-counter wait takes 0.790 µs–36.506 ms. These large
waits are retained without assigning a scheduling cause.

The module's native return probe on `unix_gc` records `ktime_get_ns` at
entry and elapsed time plus a finished counter at its return handler.
Instrumentation adds overhead and can affect scheduling. Body elapsed time
includes preemption, rather than just CPU execution. Counter visibility
does not prove that the return handler or entire native frame has departed.
Probe unregistration during unload handles probe-instance teardown.

The final external receiver close takes 0.850–5.070 µs. Another empty socket
pair creation and close requests collection, taking 27.140–142.850 µs.
The client polls collector counters first and then both reader objects,
with nominal 100 µs sleeps and a one-second timeout. In all 32 cases, the
unselected reader's final release is observed within 1.443–3.431 ms of
request start, while the selected reader remains present with one active
body, waiter and registered wait. The worker has not returned.

| Entered layout | Finish method | Cases | Request to peer release observed | Instrumented collector body | Entered read duration | Wake request to user return |
|---|---|---:|---|---|---|---|
| Ring | Data | 8 | 1.639–2.433 ms | 8.610–19.510 µs | 62.433–98.021 ms | 77.250–341.010 µs |
| Ring | Signal | 8 | 1.444–3.431 ms | 10.920–34.110 µs | 62.207–97.454 ms | 108.810–3,868.610 µs |
| Linear | Data | 8 | 1.443–2.338 ms | 8.790–35.630 µs | 62.241–99.654 ms | 87.350–137.580 µs |
| Linear | Signal | 8 | 1.513–2.718 ms | 9.630–19.060 µs | 62.187–95.835 ms | 96.680–907.470 µs |

`collect_observed_ns` includes socket creation, closes, workqueue scheduling,
file release, inspection and 2–17 poll sleeps. It is an observation interval,
not exact collection execution time. Each collection interval observes
exactly one collector return, so `collector_total_ns` equals
`collector_last_ns` per case. All 32 cases read a newer finished counter
before a subsequent inspection still found the peer reader present:
`return_observed_with_peer_alive=1`. This repeats the preceding prototype's
separation of collector counter visibility from final file-release completion.
The later return-counter check takes 0.370–0.570 µs because a return has
already been observed; it is not collector execution time.

After observing peer release, the client holds the entered read for another
30.116–30.221 ms. Every selected reader still has one entry, active body,
waiter and registered wait, no bytes or interrupts, and an incomplete worker.
Thus collection did not supply a cancellation or restart boundary for that
call. Total read duration is 62.187–99.654 ms, including the initial rooted
collection wait and both requested holds. These bounded holds do not show
that an arbitrary wait will eventually finish.

Finish method 0 writes 32 tagged bytes through the original companion writer.
All 16 reads return 32 matching bytes, validating 512 bytes and original
layout methods under the opposite task selector. Finish method 1 sends
`SIGUSR1` to the worker, with a handler installed without `SA_RESTART`.
Each of those 16 reads returns -1 with userspace `errno=EINTR` (4), exactly
one signal, and the module records its wait result `-ERESTARTSYS` (-512).
Every case has exactly one reader entry, so no attempt was replayed. The
16 interrupted attempts do not increment the module's successful-read or
successful-sleep counters; they increment its interrupted-wait counter.

Wake request to user return takes 77.250–341.010 µs for data and
96.680–3,868.610 µs for signals. These intervals include wakeup and scheduling,
not a component switch or pure handler cost. Signal case 31's 3,868.610 µs
and the long rooted collection waits remain in the CSV without assigning
individual timing causes. After user return and thread join, both reader
files are absent, no data remains, waits are unregistered and active counts
are zero. Release snapshots have no registered waits or active bodies.
Closing writers frees all allocations. The module's active counter drops
before its C return; zero alone is not proof of native frame quiescence.

The local source supports these lifetime boundaries.
[`ksys_read` in `kernel/fs/read_write.c`](../../../../../kernel/fs/read_write.c)
selects the file before invoking its read method and keeps it for that
attempt. [`__fget_light` in `kernel/fs/file.c`](../../../../../kernel/fs/file.c)
takes a referenced file when the descriptor table is shared, as it is here.
Closing the shared table entry does not revoke the entered attempt's file.
[`unix_add_edges` and `unix_vertex_dead` in `kernel/net/unix/garbage.c`](../../../../../kernel/net/unix/garbage.c)
represent passed Unix socket files and their external roots; the entered
non-socket reader does not root the socket cycle. The collector purges dead
packets, dropping their file references while the entered call keeps its
own. This experiment observes the peer reader's release rather than counting
socket allocations. [`fput` in `kernel/fs/file_table.c`](../../../../../kernel/fs/file_table.c)
can defer final file release separately; no delayed-release worker was
instrumented and individual gaps are not attributed solely to it.

The object summary is `created=64 freed=64 live=0 wrong_layout=0 reads=16
writes=16 sleeping_reads=16 entries=32 interrupted_waits=16 reader_releases=64
dirty_releases=0`. The whole module observes `started=74 finished=74
total_ns=624660 missed=0`; two returns lie outside the reported rooted and
collection intervals. Client and shell report success and unload completes.
The bounded test covers one entered call on a two-socket cycle with stable
companion writers. It does not test concurrent entry changes, arbitrary
graphs, memory pressure, restart migration or replacement of compiled code.

The guest selects `kvm-clock`, reports normal out-of-tree module taint and
the CPU 3 watchdog read timeout described above. There is no client failure,
`WARNING`, `Oops` or kernel BUG. Raw contains compressed console, successful
build output, filtered summary, tool versions, derived ranges and
`commands.json`. Raw remains untracked; temporary build directories were
removed. The existing image was read in place. No whole-image batch ran.
