# Native retry re-finds a replacement file while the original pin survives

All 32 native KVM cases pass. An original file fault pins its file, drops
mmap's read lock and sleeps. Its original VMA is unmapped and another file
is mapped at the same address before the callback is released. The resumed
callback validates original file state with no original VMA left, puts its
pin and returns VM_FAULT_RETRY. Native get_user then reads replacement bytes
in every case. Sixteen cold replacements receive a new callback with
FAULT_FLAG_TRIED; sixteen prefaulted replacements need no additional
callback. A retained file and the next address lookup therefore refer to
different objects, even inside one native user load.

The only run created by this step is
[`results/px1-mapping-retry-rebind-20261010a/`](../../../../../results/px1-mapping-retry-rebind-20261010a).
The adjacent [CSV](measurements.csv) has 32 rows, 164 columns and 20,634 bytes
with LF endings. Twenty-one repeated `run_*` columns contain the single
unload summary; do not sum them. Extraction checks the full field order,
matrix, distinct page values, original/replacement ownership snapshots,
native read verdicts, fault offsets/flags, event order and duration
differences, the temporary hole and final releases. All values come from
the full compressed console, not the filtered summary.

Three messages interrupt row 7. At 2.634284 seconds, TSC instability due to
inter-CPU skew splits `ne` / `w_final_vmas=0`. At 2.636666 seconds, a CPU0/CPU2
cycle comparison splits `n` / `ew_final_opens=1`. At 2.639211 seconds, a TSC
watchdog notice separates `new_final_opens=1` from `new_final_closes=1`.
The extractor joins only these three exact recorded pairs in sequence in a
CRLF-normalized parsing view. All fragments and values exist in raw; none
is inferred. Raw remains unchanged, including every clock diagnostic.
The filtered summary lacks continuation-only lines and is not an extraction
source. Boot reports switching to kvm-clock at 1.073092 seconds. Later it
marks TSC unstable; raw does not report a subsequent clocksource switch.
This is a timing limitation to retain, not evidence for attributing any
individual outlier. No rerun was made for cleaner timing or serial output.

Only a native C module and static C++17 client were built. QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) booted the existing image with KVM, four
vCPUs and 512 MiB. The guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, SMP PREEMPT_DYNAMIC, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. This workstream changed no test-kernel source. No eBPF,
verifier admission, component replacement, migration or code reclamation ran.

Each case creates original and replacement reader/writer pairs with distinct
allocations and three separately allocated zeroed pages each. Ring and
linear objects put common state at different offsets. Original
layout-specific mmap/open/close/fault wrappers stay attached to each object.
Task comm selects layout only at creation. Subsequent operations run with
the opposite original creation selector; cold replacement faults follow
replacement object methods even when that selector differs from them.

Ring pages place magic at byte 0, view at 4, ordinal at 8 and 32 payload
bytes at 12. Linear pages place payload at 0, ordinal at 32, view at 36 and
magic at 40. Each object receives a sequential ordinal and a page marker
`0x51000000 | (view << 16) | ordinal`, making original/replacement storage
observable even when their layouts match. These are test data, not an
admission or publication check. Container-layout validation still uses the
original ring/linear container magic. Payload bytes are `0x40 + view + page`.
No payload is mutated after creation.

The matrix is original layout 1/2 × same/different replacement layout ×
cold/prefaulted replacement × load page 0/2 × 10/40 ms hold, in that order:
32 cases. Main reserves nine anonymous PROT_NONE pages; source occupies the
middle three with read-only MAP_SHARED | MAP_FIXED. The surrounding guards
keep the fixed-address fixture inside an application-owned reservation.
VM_DONTEXPAND and VM_DONTDUMP are set. Initial mmap explicitly records one
open. No original page is prefaulted. Main closes the original reader
descriptor and confirms EBADF; the original VMA retains its file.

ARM selects the original retry path. A client thread's READ_AT ioctl uses
native get_user to read four bytes at the original layout's magic address.
Its fault captures common state, page offset, original file and mm before
unlocking. It requires an allowed first retry, takes get_file, drops mmap's
read lock, signals entry and sleeps on a completion. The original callback
never dereferences vmf or the removed VMA after unlocking. Main invokes an
UNMAP ioctl that waits for that entry with a five-second timeout and calls
vm_munmap, recording native begin/end timestamps. This wrapper arms no
release timer. Main's post-unmap inspection sees one reader retained by
the pin, zero VMAs, one close and no finished callback or read.

mincore confirms ENOMEM over the vacated source. Main installs the replacement
reader at exactly that address. In prefaulted controls it validates magic,
view, ordinal and all 96 payload bytes across the three pages. All sixteen
sets pass, with 1,536 payload bytes checked. Main then closes the replacement
reader descriptor and confirms EBADF. Ready replacement state has one
reader/VMA, one open, no close and zero or three faults. Original state
still has one pinned reader, no VMA and an unfinished callback/read.

Only now does RELEASE record delay_origin_ns and arm the original object's
hard hrtimer. A 10/40 ms intentional hold follows complete replacement setup;
it is not the time needed to replace the mapping. The timer observes one
original reader, zero original VMAs, one original close, zero completed
callbacks, one active pin, exactly one file reference and unmap_done=1.
It records wake_ns before releasing the callback. On resume the callback
accesses its referenced original file's private endpoint, validates original
allocation/layout, reads original page magic and records the same ownership
counts. Every original check passes. It puts the original file and returns
VM_FAULT_RETRY (`1024`).

Original callback flags are 2580 (`0xa14`), with ALLOW_RETRY and neither
TRIED, USER nor VMA_LOCK. In all sixteen cold replacements, exactly one
replacement callback supplies the selected page. Flags are 2612 (`0xa34`),
adding TRIED, with USER and VMA_LOCK still absent. Its entry occurs
1.670–18.180 µs after original fault_end_ns, which is recorded just after
the original sleep finishes, before its file inspection and return. In
prefaulted cases, all three replacement callbacks occur before RELEASE;
their final timestamp and count remain unchanged after the native load.
Their flags are 2644 (`0xa54`), including USER. Every replacement method
validates its own layout. There is no second original callback.

All loads succeed and return replacement data. The sixteen same-layout cases
read replacement magic, distinct from original magic. The sixteen
different-layout cases preserve the original numeric byte address: changing
ring to linear makes byte 0 a payload word; changing linear to ring makes
byte 40 a payload word. Reads therefore return `0x41414141`, `0x42424242`,
`0x43434343` or `0x44444444`, according to replacement layout and page.
The pointer is not adjusted to follow the conceptual magic field. This is
native virtual-address semantics, not a BTF-generated layout migration.

| Replacement pages | Hold after setup | Cases | Old native unmap body | Fixed replacement mmap | Native read elapsed |
|---|---:|---:|---|---|---|
| Cold | 10 ms | 8 | 3.070–21.910 µs | 2.460–13.800 µs | 10.171690–10.373300 ms |
| Cold | 40 ms | 8 | 4.620–12.210 µs | 2.560–6.850 µs | 40.173060–40.559640 ms |
| Prefaulted | 10 ms | 8 | 3.420–20.040 µs | 2.560–12.620 µs | 10.156440–10.352990 ms |
| Prefaulted | 40 ms | 8 | 4.680–21.620 µs | 2.600–13.690 µs | 40.210630–40.336370 ms |

The old UNMAP ioctl, including waiting for the reader's entry, takes
91.590 µs–105.813290 ms, retaining the long case 30. The native body starts
only after entry and takes 3.070–21.910 µs. These are different spans:
the long full ioctl is not a 105 ms VMA teardown or migration pause.
Replacement prefault/field validation takes 3.830–10.490 µs. Time from native
unmap end through ready replacement setup to RELEASE is 7.560–100.390 µs.
RELEASE ioctl takes the time to arm a timer, not time until callback resume.

Actual timer wake delays are 10.026960–10.134590 ms or
40.026090–40.158940 ms. Original gate spans, which also include work before
RELEASE, are 10.140890–10.343520 ms or 40.137170–40.499860 ms. Timer-wake
to original resume spans are 32.710–372.150 µs. Reader release follows
fault_end_ns by 2.920–57.990 µs. Client join spans are
10.129770–11.065680 ms or 40.185980–40.732090 ms, including thread teardown
after the read returns. These fixture measurements include instrumentation,
handoffs and scheduling. The raw TSC diagnostic further limits timing
interpretation. No layout ranking, pure syscall cost or latency bound is claimed.

After joining, original inspection sees zero readers/VMAs, one close,
one callback approaching return, no pin, a successful native read and
VM_FAULT_RETRY as the original callback result. Here `fault_completed`
counts callback completion instrumentation, including retries; it does not
count resolved hardware faults or prove that a machine frame has returned.
Replacement inspection still has one reader/VMA, one open, no close and
one cold or three warm faults. Final native munmap takes 7.410–93.860 µs,
closes its VMA and releases its reader. Then both writers and the reservation
are closed. Last endpoint release synchronously cancels its timer before
freeing allocation/pages. Writer/control files independently pin native
module code; the pin experiment does not reclaim that code.

Local [`maybe_unlock_mmap_for_io`](../../../../../kernel/mm/internal.h) pins a
file before releasing a fault lock, and
[`filemap_fault`](../../../../../kernel/mm/filemap.c) asks for retry after such
work. [`Fault core`](../../../../../kernel/mm/memory.c) returns early on
VM_FAULT_RETRY rather than installing a page from the removed VMA.
[`x86 handling`](../../../../../kernel/arch/x86/mm/fault.c) adds FAULT_FLAG_TRIED
and re-runs lock_mm_and_find_vma on the numeric address. The current VMA's
vm_ops selects the replacement method. A file pin keeps the entered
callback's file valid; it does not pin that address's future VMA binding.
The old ioctl times exported vm_munmap, whose cleanup lock-release mode
differs from the syscall; both acquire a killable mmap write lock. Final
replacement unmap uses the actual munmap syscall. These spans are labeled
separately; no signal behavior is tested.

The unload summary is `created=64 freed=64 live=0 wrong_layout=0
reader_releases=64 dirty_releases=0 mappings_opened=64 mappings_closed=64
map_faults=96 map_stores=0 pages_allocated=192 pages_freed=192 gated_faults=32
timer_wakes=32 read_calls=32 read_errors=0 unmap_calls=32
closes_during_fault=32 pin_gets=32 pin_puts=32 retry_returns=32`.
The client reports all 32 cases passed, PX1_EXIT=0 and successful module
unload. Raw includes ordinary module taint, stack-depth messages and the
clock diagnostics, with no client failure, WARNING, Oops or kernel BUG.

The runtime lesson is to preserve the source's distinction between an
entered callback's referenced file and a retry's newly looked-up VMA. Reusing
the saved original object for that next address lookup, or moving a saved
byte pointer to follow a conceptual field, would change these native results.
This fixture excludes multi-byte copies, concurrent remaps after RELEASE,
signals, real I/O, memory pressure, fork/exec, BTF migration, restart
transformation and actual code reclamation. Full console, empty successful
build output, filtered summary, tool versions and derived ranges are
compressed; commands.json records invocation. Raw stays untracked and
retained. Tiny temporary builds were removed, existing image read in place.
No whole-image batch ran.
