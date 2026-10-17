# A VMA retains a file and future callbacks after queued owners disappear

The real KVM execution is
[`results/px1-scm-rights-cycle-mapped-reader-20261010a/`](../../../../../results/px1-scm-rights-cycle-mapped-reader-20261010a).
The adjacent [CSV](measurements.csv) has 32 cases, 80 columns and 8,884 bytes
with LF line endings. Nineteen repeated `run_*` columns record the single
object, mapping and collector summaries; do not sum them. The extractor
checks the complete console, matrix, fault counts, payload/layout verdicts
and final releases. All rows are intact; no parsing repair was needed.

The runner built only this native C module and static C++17 client, then
used the existing image in QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`),
KVM, four vCPUs and 512 MiB memory. The guest identifies Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, `SMP PREEMPT_DYNAMIC`, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Recorded host
GCC/G++ are 13.3.0 and host ld is 2.42. No test-kernel source change, eBPF
execution, verifier admission or component replacement was involved.

Each case creates a native ring object and a linear object with distinct
layouts and reader/writer file operations. Task comm selects only creation.
Each object also allocates one zeroed native page. The ring page has magic
at byte 0, view at byte 4 and 32 payload bytes at byte 8; the linear page
has payload at byte 0, view at byte 32 and magic at byte 36. Each reader's
`mmap` selects its original VMA operations. Separate ring and linear fault
methods validate the original object's layout, record the invoked view and
return its page with the required page reference. VMA open/close callbacks
count mapping holders. The initial open is explicitly recorded in the
module's mmap method; copied or split VMAs would use its open hook but are
not exercised here.

The client makes one 4,096-byte, read-only `MAP_SHARED` mapping through the
selected reader under the opposite task creation selector. Mapping creation
takes 9.390–26.120 µs. Sixteen cases leave it untouched; sixteen inspect
magic, view and all initial payload bytes before queueing, taking
5.330–8.340 µs and one fault. The reader mmap method rejects writer endpoints,
nonzero offsets, other sizes and writable mappings, but these negative paths
are not tested. This fixture studies ownership and original callbacks, not
the complete Linux mmap or pipe contract.

Two Unix datagram receivers each queue the other receiver and one reader
via `SCM_RIGHTS`, forming a socket cycle with two non-socket leaves. Both
source reader descriptors close with `EBADF` checks and both senders close.
No reader descriptor is duplicated. Companion writers retain allocations
for inspection and mapped-page updates, but reference no reader endpoint
files. Reader presence records final reader-file release, not a numeric
reference count. Control and writers also pin native module code, so this
does not isolate the VMA's native code pin.

The matrix is two layout assignments, two selected readers, two last
receivers, two page states and two repeats: 32 cases, 64 objects and
32 mappings. Creating and closing an unrelated empty Unix socket pair
requests collection through ordinary socket release. With one external
receiver retained, an observed collector return followed by a
30.071–33.597 ms hold preserves both readers. Only the selected reader has
one VMA, with fault count equal to the prefault policy. Rooted intervals
contain 32 collector returns. Request syscalls take 7.210–189.450 µs and
subsequent return-counter waits take 0.160–8.046 ms.

The module uses a native return probe on `unix_gc`: entry records
`ktime_get_ns`, and its return handler records elapsed time and a finished
counter. This adds overhead and can affect scheduling; body elapsed time
includes preemption rather than only CPU work. Counter visibility does not
prove that the handler or entire native frame has departed. Unregistering
the probe at unload handles probe-instance teardown.

The last external receiver close takes 1.190–4.960 µs. Another empty socket
pair creation and close requests collection, taking 34.980–476.710 µs.
Polling reads collector counters before inspecting both readers, with
nominal 100 µs sleeps and a one-second timeout. All 32 cases observe the
unmapped peer reader absent within 1.409–12.734 ms of request start. The
selected reader remains present with one VMA and its unchanged fault count.
No ordinary reader method has entered or waited.

| Mapped layout | Page touched before queueing | Cases | Request to peer release observed | Instrumented collector body | Mapped layout read after collection | Final unmap |
|---|---|---:|---|---|---|---|
| Ring | No | 8 | 1.409–8.551 ms | 10.120–18.630 µs | 7.070–10.020 µs | 32.110–44.420 µs |
| Ring | Yes | 8 | 1.440–12.734 ms | 10.470–39.360 µs | 0.450–0.700 µs | 29.200–133.700 µs |
| Linear | No | 8 | 1.506–4.217 ms | 11.340–153.760 µs | 8.400–11.150 µs | 32.130–66.050 µs |
| Linear | Yes | 8 | 1.488–4.797 ms | 11.640–13.590 µs | 0.480–0.810 µs | 35.520–63.060 µs |

`collect_observed_ns` includes socket creation, closes, workqueue scheduling,
final file cleanup, inspection and 2–14 poll sleeps. It is an observation
interval, not exact collection execution time. Each collection interval
observes one collector return, so its total and last body times agree.
All 32 cases read a newer finished counter before a subsequent inspection
still finds the peer reader present. This repeats the distinction between
collector counter visibility and completed file cleanup. The later
return-counter check takes 0.390–0.650 µs because a return has already been
seen; it is not collector execution time.

After peer release, the client reads magic, view and all 32 initial payload
bytes through volatile mapped loads. In all 16 untouched cases this invokes
the original fault method after reader descriptors and queued owners are
gone: fault count changes from 0 to 1 and the recorded fault view equals
the selected layout. The prefaulted controls stay at one fault. This
distinguishes future callback ownership from merely keeping an already
installed page translation readable. These read timings include validation
and clocks, not an isolated fault-handler cost or layout-performance ranking.

A writer ioctl copies 32 new tagged bytes into the original page under the
object lock, taking 0.480–0.730 µs. The mapping observes all 1,024 updated
bytes correctly, plus unchanged magic and view fields, taking
0.220–0.330 µs per validation. After a 30.095–34.480 ms hold, the same
fields and payload still match. Reader presence and VMA count remain 1,
with one fault and one store. The shared mapping is read-only for the
application; that does not make its bytes immutable against the kernel
writer. No concurrent writer or snapshot/migration protocol is tested.

Unmap takes 29.200–133.700 µs. Subsequent inspection finds both readers
absent, VMA counts zero and one fault/store only on the selected object.
The reader release snapshot sees zero VMAs, active read bodies and waits.
Closing writers frees all 64 allocations. VMA counters decrement inside
the close callback before its C return; counters alone are not a general
native frame-quiescence proof. Case 6's 12.734 ms collection observation,
case 21's 8.046 ms rooted return wait, case 29's 34.480 ms mapping hold and
case 27's 133.700 µs unmap remain in the CSV without individual cause claims.
These instrumented elapsed times include scheduling and syscall overhead;
they are not guaranteed bounds.

The local source supplies the file-lifetime ordering.
[`__mmap_new_file_vma` and `remove_vma` in `kernel/mm/vma.c`](../../../../../kernel/mm/vma.c)
attach a referenced file to the VMA, invoke its mapping method, and close the
VMA before putting its file during removal.
[`vma_close` in `kernel/mm/internal.h`](../../../../../kernel/mm/internal.h)
invokes the close hook and replaces VMA operations with dummy hooks.
[`__do_fault` in `kernel/mm/memory.c`](../../../../../kernel/mm/memory.c)
invokes the VMA's retained fault method. The native page and object lifetimes
therefore survive descriptor removal through VMA/file ownership.
[`unix_add_edges` and `unix_vertex_dead` in `kernel/net/unix/garbage.c`](../../../../../kernel/net/unix/garbage.c)
represent passed sockets and their external roots; a mapped non-socket file
does not root this socket cycle. The peer reader's release establishes
cleanup of its queued ownership; socket allocations are not counted.
Final file release can be deferred by `fput`; its delayed worker is not
instrumented and individual timing gaps are not attributed solely to it.

The object/mapping summary is `created=64 freed=64 live=0 wrong_layout=0
reads=0 writes=0 sleeping_reads=0 entries=0 interrupted_waits=0
reader_releases=64 dirty_releases=0 mappings_opened=32 mappings_closed=32
map_faults=32 map_stores=32`. Ordinary read-body counters do not count fault
callbacks. The module observes `started=64 finished=64 total_ns=746260
missed=0`, accounted for by 32 rooted and 32 collection-interval returns.
Client and shell report success and unload completes. This bounded control
does not test fork, partial unmap, permission changes, concurrent faults,
memory pressure, migration or retirement of actual compiled code.

The guest selects `kvm-clock`, reports normal out-of-tree module taint and
a CPU 1 watchdog read timeout before module loading. It splits no result
row. There is no client failure, `WARNING`, `Oops` or kernel BUG. Raw contains
compressed console, empty successful build output, filtered summary, tool
versions, derived ranges and `commands.json`. Raw remains untracked;
temporary builds were removed. Existing image read in place; no whole-image
batch ran.
