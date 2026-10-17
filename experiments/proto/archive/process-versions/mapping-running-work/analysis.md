# Executing cancellation joins a later write; pending cancellation prevents it

All 32 native KVM cases distinguish pending from executing work queued by
an original mremap callback that returns EIO. Pending-item cancellation
returns true and prevents the body and write. Executing-item cancellation
stays blocked while the original body sleeps before its write. Once released,
that body writes, finishes, and cancellation returns false. Eight writes
occur with no VMA or reader left. This answers both an effect-removal and
rollback question: joining a running body protects its completion but does
not erase its effects or preserve the pre-body state.

The run is
[`results/px1-mapping-running-work-20261010a/`](../../../../../results/px1-mapping-running-work-20261010a).
The adjacent [CSV](measurements.csv) has 32 rows, 130 columns and 12,256 bytes
with LF endings. Twenty repeated `run_*` columns contain the one module
unload summary; do not sum them. Extraction checks complete field order,
case matrix, EIO/hole results, original VMA/fault counts, pending/entered/
completed states, cancellation result and delay, original work snapshots,
payload verdicts and final releases. This step created only this results
directory, whose analysis and small key data are published here.

Two serial messages interrupt rows. At 3.132415 seconds a CPU 3 clocksource
watchdog read timeout splits row 21's `initia` / `l_opens=1`. At 3.828256
seconds the complete PX1_RESULT unload summary splits row 30's `run_v` /
`mas=0`. The extractor reads that actual summary first and joins only these
two exact recorded fragments in its CRLF-normalized parsing view. Every
field and value is present in raw; none is inferred. Compressed raw remains
unchanged, including the watchdog diagnostic. The filtered summary lacks
continuation-only lines and is not the extraction source. Independent
console writers also make the unload line's displayed position different
from client execution order.

Only a native C module and static C++17 client were built. QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) booted the existing image with KVM, four
vCPUs and 512 MiB. The guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, SMP PREEMPT_DYNAMIC, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. No test-kernel source was changed. No eBPF, verifier
admission, migration, component switch or code retirement ran.

The fixture reuses the original reader/writer object with three separately
allocated zeroed pages and an ordered workqueue. Ring and linear objects
place common data at different offsets. Ring pages have magic at byte 0,
view at 4, ordinal at 8 and 32 payload bytes at 12. Linear pages have payload
at 0, ordinal at 32, view at 36 and magic at 40. Creation follows task comm;
the task view then stays opposite the original layout. Original layout-specific
mmap/open/close/fault/remap and work wrappers preserve original methods.
Fault selects an original page by `vmf->pgoff`; close records offset and size.
Initial mmap explicitly records open. Writer/control files independently
pin native module code; the writer retains the common allocation and pages.
The work item does not supply an independent allocation or module reference.

An ordered queue blocker enters at object creation and waits on a completion.
The original remap callback queues one effect behind it, records its original
VMA view, offset zero and three-page size, then returns -EIO. In pending
controls the blocker remains asleep, so the effect cannot enter. In executing
controls a START ioctl releases the blocker and waits for the effect's entry
completion, with a five-second timeout. The effect records its started state
then sleeps on a separate completion before writing. START takes
29.260–173.810 µs. Thus execution state is established by handoff, not inferred
from an elapsed sleep or the pending bit alone.

The effect validates its original layout before pausing. When released, it
records current reader/VMA/close counts and original view, and changes all 96 payload bytes
under the object mutex to `0x90 + layout + page`. Initial bytes are
`0x40 + layout + page`. It increments one store/run after writing. A writer
SNAPSHOT ioctl reads those bytes under the same mutex, including after the
reader and all VMAs have gone. No work body dereferences a retired VMA or
reader endpoint; explicit writer ownership keeps its allocation live.

Each case reserves nine anonymous PROT_NONE pages. Source read-only MAP_SHARED
occupies pages 3–5; the fixed destination is pages 6–8 inside the same
application-owned reservation. Source mmap takes 5.050–21.360 µs. Half the
cases prefault all three pages and validate initial fields; half leave them
untouched. Reader descriptor closure is checked with F_GETFD/EBADF. Initial
inspection sees one reader/VMA, one open and no close. Every equal-size
three-page move uses MREMAP_MAYMOVE | MREMAP_FIXED and returns EIO. The
mapping has VM_DONTDUMP without VM_DONTEXPAND/VM_PFNMAP; this run uses the
ordinary move mode only.

Failed moves take 4.740 µs–49.506960 ms, retaining the long case 24. Source
has one reader/VMA, two opens and one close from temporary-destination
cleanup. Work remains pending and has not started. Destination mincore
returns ENOMEM. All restored source fields and bytes match; cold checks
invoke one original fault per page in 3.570–63.470 µs, warm checks invoke no
new fault in 0.370–1.560 µs. All cases now have three source faults. Half
unmap source before cancellation, reaching zero VMAs/readers and two closes;
others keep one source VMA/reader until after disposition. Executing controls
then enter the effect body and stop before its write. Pending controls keep
it queued. Both states still have zero stores and completed bodies.

The matrix is two layouts × two page states × two source-release points ×
10/40 ms holds × pending/executing work, in that loop order: 32 cases.
A C++ thread times the cancellation ioctl with CLOCK_MONOTONIC. The ioctl
records entry before cancel_work_sync and records completion/result only
after it returns. Main polls for entry with a five-second timeout. In pending
controls it joins the already-completing thread before the comparison hold.
In executing controls the thread remains active while main holds the body.

| Work state | Requested hold | Cases | Cancellation return | Cancellation ioctl elapsed | Payload afterwards |
|---|---:|---:|---|---|---|
| Pending | 10 ms | 8 | true | 2.080–10.390 µs | Unchanged |
| Pending | 40 ms | 8 | true | 1.850–20.790 µs | Unchanged |
| Executing | 10 ms | 8 | false | 10.330710–10.441940 ms | Changed by original body |
| Executing | 40 ms | 8 | false | 40.344190–40.543350 ms | Changed by original body |

Actual holds take 10.093–10.141 ms or 40.084–40.225 ms. After every executing
hold, native cancellation completion is still zero, the client thread has
not returned, the work has started but has no pending bit, and there are no
completed bodies or writes. Source owner counts are unchanged. After every
pending hold, cancellation has completed and returned true, the pending bit
is clear, and no body started or write occurred. A false return therefore
does not mean cancellation did nothing: it waited for already-running code.

For executing work main releases the effect completion, then joins the
cancellation thread. Release through thread join takes 132.720–470.420 µs.
The body writes and finishes; cancellation returns false. Every such ioctl
span is at least the measured hold span. There is no racing enqueue or
successor item. Pending cancellation returns true and no body/write occurs.
Both groups then flush the ordered queue after opening any remaining gates.
Flush ioctl spans are 62.990–179.120 µs in pending controls, which still need
the blocker to finish, and 1.360–155.340 µs after executing cancellation.
These fixture times include handoffs, scheduling, instrumentation and clocks;
they are not ordinary queue latency, isolated kernel cancellation cost or
latency bounds.

All sixteen executing items write once through original layout wrappers.
Eight see one reader/VMA and one close; eight see zero readers/VMAs and two
closes. The latter show that final file/VMA release did not abort the running
body. Canceled pending controls retain zero work snapshots and writes. All
32 snapshots match 3,072 bytes: 1,536 changed and 1,536 unchanged. Snapshots
take 0.470–1.940 µs. In sixteen cases with a retained mapping, original header
and expected payload checks also pass in 0.370–0.790 µs without more faults.
Source unmap occurs before or after cancellation according to the case and
takes 4.270–40.550 µs. Final inspection sees zero readers/VMAs, two balanced
opens/closes, three stable faults and the expected store count. Release
snapshots see zero holders and two closes. Writer release destroys the
already-drained queue before freeing allocation/pages.

Local [`kernel/kernel/workqueue.c`](../../../../../kernel/kernel/workqueue.c)
separates the operations in __cancel_work_sync: it removes/disables pending
work, flushes executing work, then re-enables ordinary work. The returned
Boolean comes from pending removal. That source explicitly permits false
for non-pending work while still waiting for execution, and guarantees no
pending/executing work on return if there are no racing enqueues. It does
not unwind a C callback body or restore its written state.
[`kernel/mm/mremap.c`](../../../../../kernel/mm/mremap.c) restores source translations
and removes the temporary destination on driver error; this fixture's
[`VMA close path`](../../../../../kernel/mm/vma.c) does not cancel the driver's
separate work item. Cancellation and queue drain are explicit prototype
controls, not a product effect-ledger implementation or an actual code switch.

The unload summary is `created=32 freed=32 live=0 wrong_layout=0
reader_releases=32 dirty_releases=0 mappings_opened=64 mappings_closed=64
map_faults=96 map_stores=16 pages_allocated=96 pages_freed=96 remap_calls=32
remap_failures=32 work_queued=32 work_runs=16 work_canceled=16
work_after_release=8 work_started=16 cancel_calls=32`. All 32 client cases
pass, PX1_EXIT=0 and module unload completes. Raw/CSV retain case 24's
49.506960 ms failed move, case 19's 49.773340 ms wait to observe cancellation
ioctl entry and case 18's 63.470 µs cold validation. Entry-observation time
includes thread startup/polling and is a different span from that thread's
own cancellation ioctl. No causal attribution, layout ranking or guaranteed
bound is claimed. Work counters alone do not establish frame quiescence;
this control additionally waits through cancel_work_sync and queue flush.

The controlled body pause dominates executing-cancellation time. This run
excludes racing producers, rearming, running-plus-pending successors,
undo of written bytes, concurrent faults/writes, arbitrary driver cleanup,
allocation-failure injection, memory pressure, fork/exec and code retirement.
The guest records normal module taint, stack-depth messages and the CPU 3
watchdog timeout. There is no client failure, WARNING, Oops or kernel BUG.
Full console, successful empty build output, filtered summary, tool versions
and derived ranges are compressed; commands.json records invocation. Raw
remains untracked and retained. Tiny temporary builds were removed; existing
image read in place. No whole-image batch ran.
