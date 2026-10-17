# An inherited file mapping retains future callbacks

The real KVM execution is
[`results/px1-scm-rights-cycle-inherited-mapping-20261010a/`](../../../../../results/px1-scm-rights-cycle-inherited-mapping-20261010a).
The adjacent [CSV](measurements.csv) contains 32 cases, 93 columns and
10,875 bytes with LF line endings. Nineteen repeated `run_*` columns record
the single object, mapping and collector summaries; do not sum them. The
extractor reads the complete compressed console and checks the matrix,
holder counts, original fault view, payload verdicts, child exits and final
release snapshots. All result rows are intact; no parsing repair was needed.

The runner built only this native C module and static C++17 client and booted
the existing image in QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`), KVM,
four vCPUs and 512 MiB memory. The guest identifies Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, `SMP PREEMPT_DYNAMIC`, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. No test-kernel source change, eBPF execution, verifier
admission or component replacement was involved.

Each case reuses the preceding prototype's bounded native ring and linear
objects, each with reader/writer files, a mutex, wait queue and one zeroed
page. Task comm selects creation only. The ring page has magic at byte 0,
view at byte 4 and 32 payload bytes at byte 8; the linear page has payload
at byte 0, view at byte 32 and magic at byte 36. Distinct reader mmap methods
choose original ring or linear VMA operations. The fault methods validate
their original layout, record the invoked view and supply the page with a
page reference. Open/close callbacks count VMA holders; initial mmap
explicitly calls the open hook. This fixture studies ownership and future
methods rather than the complete Linux pipe or mmap contract.

The client maps one 4,096-byte page read-only with `MAP_SHARED` under the
opposite task creation selector. Sixteen cases inspect the original magic,
view and initial payload before queueing; sixteen leave the page untouched.
Each Unix datagram receiver queues the other receiver and one reader file
through `SCM_RIGHTS`. Source reader descriptors close with `EBADF` checks,
and both senders close. With one receiver descriptor retained, a collection
requested by creating and closing an unrelated empty Unix socket pair and
a 30.163–34.924 ms hold leave both readers alive. The rooted intervals
observe 32 collector returns. Root request syscalls take 7.780–677.800 µs;
return-counter waits take 0.201–10.944 ms.

After the last receiver descriptor closes, the client creates two anonymous
control pipes and forks. No Unix socket or source reader descriptor remains
to be inherited. The child closes both inherited companion writers and the
control device, closes unused pipe ends, then reports ready and waits. It
keeps only standard descriptors, its two control pipe ends and the inherited
reader mapping. These ordinary pipe ends do not reference the probe's reader
or socket cycle. The parent retains the writers and control device for
inspection and page updates. They retain object allocation and native module
code but no reader file. This does not isolate a VMA's native module code pin.

Fork return in the parent takes 0.121–7.030 ms. Waiting for child ready after
unused-end closure takes 3.690 µs–5.113 ms and excludes fork time; it includes
scheduling and the child's descriptor closes. Once ready, inspection finds
the selected reader present with two VMA holders and fault count unchanged
at zero or one. Reader presence records final reader-file release, not its
numeric reference count. Both parent and child retain the opposite task
creation selector, so subsequent access must use the mapping's original
methods rather than that selector.

Another empty Unix socket pair requests collection, taking 44.460–985.770 µs.
The parent reads collector counters before checking both native objects,
using nominal 100 µs poll sleeps and a one-second timeout. It observes the
unmapped peer's reader released within 1.360–9.230 ms from request start,
after 1–13 poll sleeps. The selected reader remains present with two VMAs
and no additional fault. Each interval observes one collector return.
Thirty of the 32 cases see a newer return counter before a subsequent
inspection still finds the peer reader alive. A later return-counter check
takes 0.360–0.570 µs because a return has already been observed.

The module's native return probe on `unix_gc` records entry time and elapsed
time at its return handler, adding overhead. Collection-interval body times
are 9.190–852.100 µs; these include preemption. Request-to-release observations
also include syscalls, workqueue scheduling, final file cleanup and polling.
Counter visibility does not prove that the return handler or entire native
frame has departed. Final file release may be deferred by `fput`; that worker
is not separately instrumented and no individual timing gap is attributed
solely to it.

Parent unmap takes 11.230–20.780 µs and reduces mapping holders from two to
one. Reader presence remains one. For a further 30.137–33.982 ms the child
waits without accessing the page, with one VMA and the parent's unchanged
fault count. The parent then signals the child through the control pipe.
The child validates original magic, view and all 32 initial bytes through
volatile loads. This takes 9.410–17.700 µs, including the fault, validation
loop and clocks. Every case adds exactly one original fault; a parent's
prefault does not supply the child's translation in this fixture.

| Original layout | Parent prefault | Cases | Request to peer release observed | Parent unmap | Child first access and validation | Child unmap |
|---|---|---:|---|---|---|---|
| Ring | No | 8 | 1.745–6.525 ms | 11.730–20.780 µs | 9.410–13.480 µs | 27.350–41.790 µs |
| Ring | Yes | 8 | 2.066–9.230 ms | 12.780–19.400 µs | 9.650–14.900 µs | 31.140–141.360 µs |
| Linear | No | 8 | 1.360–5.089 ms | 11.230–16.060 µs | 9.570–16.320 µs | 29.070–42.430 µs |
| Linear | Yes | 8 | 1.790–5.114 ms | 13.530–19.410 µs | 10.080–17.700 µs | 26.690–59.600 µs |

The parent's writer ioctl updates all 32 payload bytes in the original page
under the object lock, taking 0.750–1.960 µs. After a 30.135–32.685 ms hold,
inspection still finds one reader, one VMA, `prefault + 1` faults and one
store. A control pipe signal lets the child validate all 1,024 updated bytes
and both unchanged layout fields, taking 0.660–1.770 µs per case. All match.
Writes and child checks are ordered by the control pipes: this does not test
concurrent faults/writes, a snapshot protocol or migration.

The parent finally signals child unmap. The child's unmap takes
26.690–141.360 µs, then it reports completion, closes its pipes and exits
zero. Parent wait takes 8.960–39.810 µs after receipt of that report. Final
inspection sees both readers absent, all VMA counts zero, faults only on
the selected object (`prefault + 1`) and one store only there. Reader-file
release snapshots see zero VMAs, active read bodies and wait entries. Writer
closes free all 64 objects. No ordinary reader method entered or slept;
the read-body counters do not count fault callbacks. VMA counters decrement
inside the close callback before its C return, so they are not by themselves
a proof of frame quiescence.

The local source explains the extra fault and file lifetime.
[`dup_mmap` in `kernel/mm/mmap.c`](../../../../../kernel/mm/mmap.c) invokes the copied
VMA's open hook, obtains a file reference and calls `copy_page_range`.
[`vma_needs_copy` in `kernel/mm/memory.c`](../../../../../kernel/mm/memory.c) permits
skipping page-table copies when neither `VM_COPY_ON_FORK` nor an `anon_vma`
requires them. This ordinary shared read-only file mapping has neither.
It inherits its file and operations while its page translations can be
reconstructed by later faults. `__do_fault` calls those retained operations.
[`remove_vma` in `kernel/mm/vma.c`](../../../../../kernel/mm/vma.c) calls the VMA
close hook before putting its file. Parent unmap thus closes one holder;
only child unmap removes the last mapping owner and permits reader release.
[`unix_add_edges` and `unix_vertex_dead` in `kernel/net/unix/garbage.c`](../../../../../kernel/net/unix/garbage.c)
represent socket edges and external roots. This non-socket mapped reader
does not root the socket cycle. Peer reader release demonstrates cleanup of
its queued ownership; socket allocation counts are not measured.

The module summary is `created=64 freed=64 live=0 wrong_layout=0 reads=0
writes=0 sleeping_reads=0 entries=0 interrupted_waits=0 reader_releases=64
dirty_releases=0 mappings_opened=64 mappings_closed=64 map_faults=48
map_stores=32`. The 64 opens/closes are 32 parent mappings and 32 inherited
child mappings; 48 faults are 16 parent prefaults plus 32 child faults.
Collector totals are `started=64 finished=64 total_ns=1675240 missed=0`,
accounted for by 32 rooted and 32 collection-interval returns. Client and
shell report success and module unload completes.

Case 19's 7.030 ms fork, case 5's 852.100 µs instrumented collector body,
case 27's 9.230 ms peer-release observation and case 7's 141.360 µs child
unmap remain in the CSV. No individual cause or guaranteed bound is claimed.
This bounded test does not cover exec, VMA splitting, writable/private
mappings, multiple generations of fork, memory pressure, migration or
retirement of actual compiled methods.

The guest selects `kvm-clock` and reports normal out-of-tree module taint.
There is no client failure, `WARNING`, `Oops`, kernel BUG or watchdog read
timeout. Raw contains compressed console, successful empty build output,
filtered summary, compiler/QEMU versions, derived ranges and `commands.json`.
Raw remains untracked and retained; temporary builds were removed. The
existing image was read in place and no whole-image batch ran.
