# Socket ownership and retained file ownership have different roots

The real KVM execution is
[`results/px1-scm-rights-cycle-retained-reader-20261010a/`](../../../../../results/px1-scm-rights-cycle-retained-reader-20261010a).
Its adjacent [CSV](measurements.csv) contains 32 cases, 61 columns and 7,107
bytes with LF line endings. Fifteen repeated `run_*` columns record the
single object summary and collector summary; do not sum them. The extractor
checks the complete console, case matrix, payload verdicts and release
counts. All console rows are intact; no parsing repair was needed.

The runner built only this native C module and static C++17 client, then used
the existing kernel image in QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`)
with KVM, four vCPUs and 512 MiB memory. The guest identifies Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, `SMP PREEMPT_DYNAMIC`, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Recorded host GCC
and G++ are also 13.3.0, and host ld is 2.42. No kernel source change, eBPF
execution, verifier admission or component replacement was involved.

Each case creates two objects with different layouts and file operations:
one ring, one linear. Task comm selects the layout only at creation. Each
object has separate reader and writer endpoint files. Two Unix datagram
receivers each queue the other receiver file and one reader using
`SCM_RIGHTS`, making a two-socket cycle with two non-socket leaves. Before
queueing, the client duplicates the selected reader with `F_DUPFD_CLOEXEC`.
Both source reader descriptors close with `EBADF` checks, and both sender
descriptors close. Companion writers remain for inspection: they retain
allocations but hold no reference to the reader endpoint files. Reader
presence is whether final reader-file release has run, not a numeric
reference count. Control and writer files also pin the native module, so the
experiment does not isolate reader code pins.

The matrix is two layout assignments, two retained-reader choices, two
last-receiver choices and four repeats: 32 cases, 64 objects. With one
external receiver descriptor left, the client creates and closes an unrelated
empty Unix socket pair to request collection through ordinary socket release.
It waits for an observed collector return, then holds the root for
30.098–30.230 ms. Both readers remain present in every rooted control, with
no reader entries, active bodies, waits, interrupts or payload. These rooted
intervals contain 35 collector returns.

The native module uses a return probe on the test kernel's `unix_gc`.
Entry records `ktime_get_ns`; the return handler records elapsed time and
increments its finished counter. An ioctl reads these counters. Probe
instrumentation adds overhead and may affect scheduling. Body elapsed time
includes preemption, rather than measuring only CPU work. Counter visibility
does not prove that the return handler or entire native frame has departed;
unregistering the probe at unload handles probe-instance teardown.

Closing the final external receiver takes 0.930–53.550 µs. The client records
a collector baseline, then creates and closes another empty socket pair.
`collect_trigger_ns`, 27.990–121.350 µs, includes creation and both closes.
It polls collector counters first, then both readers' presence, with nominal
100 µs sleeps and a one-second timeout. Every case observes the unretained
reader absent within 1.214–2.328 ms of trigger start, while the retained reader
is still present with no entries or pending activity. These are observation
intervals including workqueue scheduling, final file cleanup and 6–12 poll
delays, rather than exact collection execution time.

| Retained layout | Receiver closed last | Cases | Request to peer release observed | Instrumented collector body | Retained 32-byte read | Final retained close |
|---|---:|---:|---|---|---|---|
| Ring | 0 | 8 | 1.853–2.149 ms | 9.550–18.380 µs | 0.870–1.640 µs | 2.410–12.050 µs |
| Ring | 1 | 8 | 1.214–2.212 ms | 9.020–19.060 µs | 0.910–1.640 µs | 9.210–15.740 µs |
| Linear | 0 | 8 | 1.769–2.328 ms | 10.550–25.290 µs | 0.830–1.490 µs | 7.020–13.130 µs |
| Linear | 1 | 8 | 1.330–2.301 ms | 11.210–23.600 µs | 0.820–1.460 µs | 6.390–12.130 µs |

All 32 collection intervals contain exactly one observed collector return.
`collector_total_ns` and `collector_last_ns` therefore agree per case. In all
32 cases, a finished counter newer than the baseline was read before a
subsequent inspection still found the unretained reader present. This
ordered observation is recorded by `return_observed_with_peer_alive=1`.
It establishes that observing this counter alone does not establish final
reader-file release. The later `collect_return_wait_ns` check takes
0.360–0.680 µs because a return has already been observed; it is not collector
execution time.

After the peer's release, the retained descriptor remains open with
`FD_CLOEXEC` and its original layout. The task's creation selector is the
opposite layout. Writing 32 tagged bytes through its companion writer and
reading through the retained descriptor validates the original file methods
and layout, with zero bad bytes across 1,024 bytes and zero layout errors.
The read takes 0.820–1.640 µs and never sleeps. A further
30.114–30.256 ms hold leaves exactly the retained reader present, with one
entry and no active bodies, waits, queued data or interrupts. Closing this
descriptor takes 2.410–15.740 µs and leaves both readers absent. Final release
snapshots have no active bodies or registered waits. Closing both writers
then frees both allocations. These timing ranges describe this instrumented
guest run, not guaranteed bounds or a comparison of layout performance.

The local source explains the ownership distinction.
[`unix_add_edges` in `kernel/net/unix/garbage.c`](../../../../../kernel/net/unix/garbage.c)
builds graph edges for passed Unix socket files; non-socket files are skipped.
`unix_vertex_dead` checks external socket-file references and edges outside
the strongly connected set. A retained reader file is not an external socket
root. Discarding the dead cycle's packets drops their reader references, but
[`f_dupfd` in `kernel/fs/file.c`](../../../../../kernel/fs/file.c) has already
installed a separate reference to the retained file. That file's methods and
allocation remain available until its final reader-file reference drops.
The observed peer release establishes cleanup of its queued ownership; this
prototype does not separately count socket allocations.

[`fput` and `__fput_deferred` in `kernel/fs/file_table.c`](../../../../../kernel/fs/file_table.c)
can schedule final file release separately; kernel-thread callers use delayed
work. This is consistent with collector-counter visibility preceding peer
release. No delayed-release worker was instrumented, so individual timing
gaps are not attributed solely to that mechanism. A component's effect ledger
must distinguish removal of queued references from retained references and
completion of release callbacks before retiring methods or data layouts.

The object summary is `created=64 freed=64 live=0 wrong_layout=0 reads=32
writes=32 sleeping_reads=0 entries=32 interrupted_waits=0 reader_releases=64
dirty_releases=0`. The whole module observes `started=67 finished=67
total_ns=585160 missed=0`: the 35 rooted and 32 collection interval returns
account for all 67. Client and shell report success and module unload
completes. This bounded experiment covers a two-socket cycle with one stable
retained reader; it does not establish arbitrary graphs, concurrent changes,
memory pressure or safe replacement of actual compiled eBPF components.

The guest selects `kvm-clock` and reports normal out-of-tree module taint.
There is no client failure, `WARNING`, `Oops` or kernel BUG. Raw contains
compressed console, successful build output, filtered summary, actual tool
versions, derived ranges and `commands.json`. Raw is retained untracked;
temporary build directories were removed. The existing image was read in
place. No whole-image batch ran.
