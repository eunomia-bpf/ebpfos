# Work queued by a failed remap survives VMA and reader cleanup

All 32 native KVM cases queued an original work callback from a driver
mremap method that then returned EIO. The source mapping was restored and
the temporary destination closed, but the item remained pending. In eight
allowed cases it later ran with no VMA holders or reader file remaining
and changed the original pages. Sixteen explicit pending-item cancellations
prevented invocation and payload changes. This answers a concrete failure
cleanup question: restoring mapping state does not reverse a workqueue
effect made by the callback that failed.

The run is
[`results/px1-mapping-failed-work-20261010a/`](../../../../../results/px1-mapping-failed-work-20261010a).
The adjacent [CSV](measurements.csv) has 32 rows, 127 columns and 11,643 bytes
with LF endings. Eighteen repeated `run_*` columns contain the one unload
summary; do not sum them. Extraction checks complete field order, case
matrix, EIO/hole verdicts, original VMA/fault counts, pending and invocation
states, cancellation results, work entry snapshots, payload verdicts and
final releases. This step created only this results directory, whose
analysis and small key data are published here.

At 1.982005 seconds a mouse announcement interrupts row 0 between
`held_last_close_pages=` and `3 held_pending=1`. The extractor normalizes
CRLF in its parsing view and joins only that exact recorded fragment.
Every value is present in raw; none is inferred. Full compressed console is
unchanged. The filtered summary omits continuation-only lines and is not
the extraction source.

Only the native C module and static C++17 client were built. QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) booted the existing image with KVM, four
vCPUs and 512 MiB. The guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, SMP PREEMPT_DYNAMIC, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. No test-kernel source was changed. No eBPF, verifier
admission, component switch, migration or actual code retirement ran.

The fixture reuses the previous three-page native reader/writer object.
Ring and linear structs place common data at different offsets. Ring pages
store magic at byte 0, original view at 4, ordinal at 8 and 32 payload bytes
at 12. Linear pages store payload at 0, ordinal at 32, view at 36 and magic
at 40. Each object owns three separately allocated zeroed pages. Task comm
selects creation, then remains opposite the original layout. Distinct
original mmap/open/close/fault/remap and work wrappers validate original
layout. Fault uses `vmf->pgoff` to select an original page. Close records
VMA offset and size; initial mmap records its open explicitly.

Each object also owns an ordered workqueue with two distinct work items.
A blocker is queued at creation and signals its entry, then waits on a
completion. Creation waits for that entry before returning file descriptors,
with a five-second timeout. The failing remap method queues the effect
behind that blocker. It records enqueue time and the original destination
VMA view/offset/size, then returns -EIO. While the blocker waits, the effect
is pending and has not entered its body. No time-based delayed-work expiry
or scheduling assumption establishes this ordering.

The effect body records native queue-to-entry elapsed time, original view
and current reader/VMA/close counts. It writes 32 payload bytes on each
original page under the object mutex, using `0x90 + layout + page`, then
increments store and run counters. Initial payloads are `0x40 + layout +
page`. The writer's SNAPSHOT ioctl copies all 96 payload bytes under the
same mutex. It can inspect changes even when no user mapping remains.
No work item dereferences a closed VMA or freed reader endpoint; it accesses
the common allocation retained by the companion writer.

The client reserves nine anonymous PROT_NONE pages and installs the three-
page read-only MAP_SHARED source at pages 3–5. Fixed destination is pages
6–8, inside the same reservation. No unrelated file occupies it. Mmap takes
5.330–21.280 µs. Half the cases prefault all pages; other cases leave them
untouched. The reader descriptor then closes and F_GETFD returns EBADF.
Source initially has one reader/VMA, one open, no close and no queued effect.
Both writer and control files independently pin native module code. The
workqueue does not establish its own module or allocation reference; those
explicit fixture owners make the experiment safe and limit its conclusions.

The matrix is two original layouts × two page states × ordinary/DONTUNMAP
move × before/after final source release × allow/cancel work, in that loop
order: 32 cases. Moves use equal three-page lengths, MREMAP_MAYMOVE |
MREMAP_FIXED and optionally MREMAP_DONTUNMAP. The mapping has VM_DONTDUMP
and lacks VM_DONTEXPAND/VM_PFNMAP. Each original remap callback queues once
and returns EIO. Failed syscall elapsed time is 4.910–42.070 µs. Immediately
afterwards, source has one reader/VMA, two opens and one close, with no new
faults. The original remap view, page offset zero and three-page size match.
The queued item is pending with zero invocations and zero writes. mincore
on destination returns ENOMEM: the temporary destination has been removed.

All source fields and initial bytes then match. Cold validation invokes
one original fault per page in 3.000–10.790 µs; warm validation invokes no
new fault in 0.370–0.580 µs. Every case reaches three faults, one per page.
In after-release cases, the client now unmaps the source: VMAs/readers become
zero and opens/closes balance at two. In before-release cases, one source
VMA/reader remains with one close. Both states still have a pending item,
zero runs and zero writes. A requested 30 ms hold lasts 30.114–30.259 ms
and preserves that condition. These observations demonstrate pending work
surviving destination cleanup and, in half the cases, final reader release.

| Disposition and release point | Cases | Pending before decision | Effect afterwards |
|---|---:|---:|---|
| Allow, source still mapped | 8 | 1 | Runs once with one VMA/reader and one close; changes pages |
| Allow, source reader released | 8 | 1 | Runs once with zero VMAs/readers and two closes; changes pages |
| Cancel, source still mapped | 8 | 1 | No run, no write; cancellation returns true |
| Cancel, source reader released | 8 | 1 | No run, no write; cancellation returns true |

Cancellation is a writer ioctl calling cancel_work_sync on the still-pending
item while the blocker remains asleep. All 16 return true, meaning a pending
item was removed, in 0.950–7.150 µs. The client then opens the blocker's
completion and flushes the ordered workqueue. That release-and-flush ioctl
takes 0.095900–0.302100 ms in canceled controls and 0.101680–2.361460 ms in
allowed controls. It waits for the blocker and any allowed effect body to
finish. These times include the fixture gate and worker scheduling; they
are not isolated work cancellation or ordinary queue latency under load.

All 16 allowed items run once through their original layout wrapper and
write once. Their recorded queue-to-entry delay is 30.247–32.525 ms, dominated
by the intentionally imposed 30 ms hold. Before-release runs see one reader,
one VMA and one close; after-release runs see zero readers/VMAs and two
closes. Canceled controls retain zero run snapshots and zero writes.
No pending effect remains after flush.

Snapshots match all 3,072 bytes: 1,536 changed bytes in allowed cases and
1,536 unchanged bytes in canceled cases. In the 16 before-release cases,
source mapping checks also match original headers and expected payloads,
with 768 changed and 768 retained bytes, and add no faults. Those checks take
0.390–0.720 µs among the mapped cases. Snapshots take 0.440–51.220 µs.
Source unmap occurs before or after disposition according to the case and
takes 4.280–36.540 µs overall. Final inspection sees zero VMAs/readers,
two balanced opens/closes and three stable faults. Release snapshots see
zero VMA holders and two closes. The reservation and writer are then removed;
the object's final release opens any remaining blocker, cancels any remaining
effect and destroys the queue before freeing pages/allocation. In the tested
path the client already flushed it, so that final safeguard performs no
additional effect invocation or measured cancellation.

Local [`kernel/mm/mremap.c`](../../../../../kernel/mm/mremap.c) copies a temporary
VMA, moves page tables, calls the driver, then restores translations and
removes the temporary VMA on error. It does not know this driver's separate
work item. [`kernel/mm/vma.c`](../../../../../kernel/mm/vma.c) invokes the driver's
close before file release; this fixture's close updates mapping counts and
does not cancel work. [`kernel/kernel/workqueue.c`](../../../../../kernel/kernel/workqueue.c)
provides cancel_work_sync for pending removal and synchronization, and
flush_workqueue for waiting on queued work. Ordered execution is provided
by alloc_ordered_workqueue in
[`kernel/include/linux/workqueue.h`](../../../../../kernel/include/linux/workqueue.h).
The explicit cancellation is a prototype control illustrating an inverse;
it is not a product implementation or a claim that every driver omits one.

The unload summary is `created=32 freed=32 live=0 wrong_layout=0
reader_releases=32 dirty_releases=0 mappings_opened=64 mappings_closed=64
map_faults=96 map_stores=16 pages_allocated=96 pages_freed=96 remap_calls=32
remap_failures=32 work_queued=32 work_runs=16 work_canceled=16
work_after_release=8`. Source faults comprise 48 prefaults and 48 cold
post-error faults. All 32 client cases pass, PX1_EXIT=0 and module unload
completes. Raw and CSV retain case 10's 2.361460 ms drain and 32.525360 ms
controlled queue delay, case 25's 51.220 µs snapshot and case 16's 42.070 µs
failed move. No individual cause, layout ranking or guaranteed bound is
claimed. Native counters update inside callback frames; counters alone do
not prove quiescence, while this cleanup also explicitly flushes the queue.

This bounded control excludes already-executing cancellation, rearming,
multiple producers, concurrent fault/write access, arbitrary driver cleanup,
allocation-failure injection, memory pressure, fork/exec and actual code
replacement. The guest includes normal module taint, mouse and stack-depth
diagnostics with no client failure, watchdog diagnostic, WARNING, Oops or
kernel BUG. Full console, successful empty build output, filtered summary,
tool versions and derived ranges are compressed; commands.json records
invocation. Raw is retained untracked, tiny temporary builds were removed,
existing image read in place, and no whole-image batch ran.
