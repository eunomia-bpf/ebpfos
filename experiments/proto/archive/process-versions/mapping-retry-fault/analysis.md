# VMA teardown finishes before a pinned-file retry fault returns

All 32 native KVM cases pass. Sixteen original faults keep mmap's read lock
while sleeping; unmap waits and original close follows callback completion.
Sixteen instead pin the original reader file before dropping that lock.
Unmap finishes with the original VMA closed and the callback still sleeping.
At timer wake and callback resume there are zero VMAs, one close and one
reader retained by exactly one original-file reference. Every resumed
callback validates original file state and magic under the opposite task
creation view. It puts the pin and returns VM_FAULT_RETRY. All sixteen
native get_user loads then return EFAULT for the unmapped address. All
locked-control reads succeed. All objects, pages and file pins are released.

The only run created by this step is
[`results/px1-mapping-retry-fault-20261010a/`](../../../../../results/px1-mapping-retry-fault-20261010a).
The adjacent [CSV](measurements.csv) has 32 rows, 94 columns and 11,974 bytes
with LF endings. Twenty-one repeated `run_*` columns contain the single
unload summary; do not sum them. Extraction checks the complete field order,
matrix, original fault offsets, VMA/file ownership snapshots, native read
verdicts, callback results, event order and duration differences, unmapped
holes and final releases. Every value comes from the full compressed console.

An input-device announcement at 1.875135 seconds interrupts row 0 between
`timer_` and `file_refs=1`. The extractor joins only that exact recorded pair
in its CRLF-normalized parsing view; both fragments and every value are in
raw. No field is inferred. Raw remains unchanged including the message.
The filtered summary lacks continuation-only lines and is not the extraction
source. The guest records ordinary out-of-tree module taint and stack-depth
messages, with no watchdog timeout, client failure, WARNING, Oops or kernel
BUG. No rerun was made to clean console output or timing outliers.

Only a native C module and static C++17 client were built. QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) booted the existing image with KVM, four
vCPUs and 512 MiB. The guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, SMP PREEMPT_DYNAMIC, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. This workstream changed no test-kernel source. No eBPF,
verifier admission, migration, code switch or old-code reclamation ran.

The fixture has original reader/writer files, a common allocation, three
separately allocated zeroed pages and a hard hrtimer. Ring and linear objects
place common state at different offsets. Ring pages place magic at byte 0,
view at 4, ordinal at 8 and 32 payload bytes at 12. Linear pages place
payload at 0, ordinal at 32, view at 36 and magic at 40. Original
layout-specific mmap/open/close/fault wrappers remain attached to the file
and VMA. Creation follows task comm; all later operations run with the
opposite creation selector. Initial mmap explicitly records one open. The
three-page, read-only MAP_SHARED mapping has VM_DONTEXPAND and VM_DONTDUMP.
No page is prefaulted. Closing the reader descriptor is checked with
F_GETFD/EBADF. Initial state has one retained reader/VMA and no fault or close.

The matrix is two layouts × lock-retaining/pinned retry × read page 0/2 ×
10/40 ms release delay × two repetitions, in that order. ARM selects the
lock mode. A client thread's READ_AT ioctl performs native get_user of the
original magic word. The original fault records its flags, page offset,
entry time and file pointer before any lock is dropped. The retry branch
requires ALLOW_RETRY on a first attempt, without RETRY_NOWAIT, TRIED or
VMA_LOCK; these conditions protect the lock-drop protocol. All observed
flags are 2580 (`0xa14`): ALLOW_RETRY, KILLABLE, INTERRUPTIBLE and
ORIG_PTE_VALID, with neither USER nor VMA_LOCK.

The retry branch takes get_file of the original reader, records an active
pin, and drops mmap's read lock. It then signals entry and sleeps on a
completion. Page ordinal, common state, original file and mm were captured
before unlocking. It does not dereference vmf or the original VMA after that
unlock. The lock-retaining branch signals entry and sleeps without dropping
the lock or taking an additional file reference.

The unmapper thread invokes an ioctl wrapping vm_munmap. The wrapper waits
for fault entry with a five-second timeout, records unmap_begin_ns, and
uses distinct release points for the two protocols. For the locked control
it records delay_origin_ns and arms the timer before calling vm_munmap.
For the retry case it calls vm_munmap first, records unmap_end_ns and done,
then records delay_origin_ns and arms the timer. This deliberately guarantees
that the retry callback remains held through VMA cleanup; it does not
estimate how often unsynchronized real faults overlap cleanup. No userspace
fault is needed to release the gate while a competing mmap writer waits.

At timer entry, the locked case has readers=1, vmas=1, closes=0,
fault_completed=0, pins=0, file_refs=1 and unmap_done=0. The retry case has
readers=1, vmas=0, closes=1, fault_completed=0, pins=1, file_refs=1 and
unmap_done=1. Thus the same file-reference count represents different
ownership: the VMA in the locked case and the explicit pin in the retry
case. The timer records wake_ns before completing the fault's gate.

On resume, both branches dereference the original file's private endpoint,
confirm its common allocation and reader identity, validate original layout,
read its original page magic, and record file/reader/VMA counts. All checks
pass. The retry branch does so with no original VMA left. It records
VM_FAULT_RETRY (`1024`), increments the callback-finish counter, clears its
pin counter and puts the file reference before returning. The locked branch
supplies the original page using get_page, increments the same counter and
returns zero. Here `fault_completed` counts callbacks approaching return,
including a retry; it is not a count of successfully resolved hardware
faults, nor proof that the callback's machine frame has returned.

| Callback mode | Release delay | Cases | Native unmap body | Client unmap ioctl |
|---|---:|---:|---|---|
| Retains read lock | 10 ms | 8 | 10.178650–10.570430 ms | 10.186890–10.588410 ms |
| Retains read lock | 40 ms | 8 | 40.247860–40.643980 ms | 40.257990–40.657160 ms |
| Pins file, drops lock | 10 ms after unmap | 8 | 9.390–20.950 µs | 12.820–65.410 µs |
| Pins file, drops lock | 40 ms after unmap | 8 | 7.690–18.790 µs | 10.350–62.240 µs |

Native unmap body timing includes timer arm in the locked controls and
excludes it in retry cases. Client ioctl spans include waiting for the
fault-entry handoff and arming the release timer. Therefore the body spans
are not identical instrumentation costs or pure syscall costs. The large
locked wait follows its deliberate gate, while retry-case teardown does
not wait for that gate. These are measured fixture times, not latency bounds.

Locked-control callback wake precedes close by 63.370–230.250 µs. In retry
cases close precedes callback wake/resume by 10.094670–15.656010 ms or
40.132140–40.295990 ms. These intervals measure close_ns to fault_end_ns,
which is recorded immediately after the callback's completion wait returns,
before its original-file inspection or machine return. File reader release
follows fault_end_ns by 5.660–122.470 µs in retry cases and
68.730–233.870 µs in locked cases.

Actual timer wake delays from delay_origin_ns are 10.033910–10.197660 ms
and 40.066470–40.150540 ms for locked controls; retry cases are
10.021920–10.033280 ms and 40.049650–40.181860 ms. Time from fault entry
through its gate is 10.138020–10.507070 ms or 40.254050–40.527210 ms in
locked controls; retry cases are 10.107820–15.875600 ms or
40.149820–40.335270 ms. Row 13 retains a 5.625640 ms timer-wake to
fault-resume gap and a 15.902470 ms read. No cause is attributed to that
outlier. Fault-entry to unmap-begin gaps are 8.330–364.680 µs for locked
controls and 1.020–203.570 µs for retry cases. These are different spans.

All sixteen locked reads return original magic, taking
10.165230–10.528650 ms or 40.296360–40.572120 ms. Every retry load returns
EFAULT with a zero native destination, taking 10.128720–15.902470 ms or
40.171020–40.358450 ms. No replacement mapping is installed at that address.
The retried architecture lookup therefore encounters the hole instead of
calling the original method again: one original callback per case, on the
selected page only. Final mincore returns ENOMEM over all three pages.
Inspection sees zero readers/VMAs, one balanced open/close, no writes and
both ioctls done. Original reader release sees zero VMAs and one close.
The writer is closed only after both threads join; last endpoint release
synchronously cancels the timer before freeing all pages and allocation.

Local [`maybe_unlock_mmap_for_io`](../../../../../kernel/mm/internal.h) takes
get_file before releasing the fault lock on an allowed first retry attempt.
[`filemap_fault`](../../../../../kernel/mm/filemap.c) can do I/O after that release,
put its pinned file, and return VM_FAULT_RETRY so the caller re-finds the
VMA. This fixture exercises that ownership pattern without actual file I/O.
[`Memory fault handling`](../../../../../kernel/mm/memory.c) returns early on
VM_FAULT_RETRY and explicitly warns that VMA may be destroyed after a
lock-dropping handler. [`x86 handling`](../../../../../kernel/arch/x86/mm/fault.c)
routes this kernel-mode load through mmap locking, then re-finds VMA after
retry; native exception fixup allows get_user to fail safely for the hole.

[`vm_munmap`](../../../../../kernel/mm/mmap.c) shares __vm_munmap with the syscall,
but passes unlock=false; the syscall passes true. Both acquire the killable
mmap write lock. [`VMA cleanup`](../../../../../kernel/mm/vma.c) can downgrade
for the syscall; the helper holds write locking through cleanup. We time
the helper wrapper, not the syscall's complete path or signal behavior.
remove_vma closes the original VMA before putting its retained file.
[`fput`](../../../../../kernel/fs/file_table.c) defers final cleanup in this task
context; reader release is measured separately from VMA close. The writer
independently retains common allocation/pages. Keeping the original reader
file referenced protects the reader endpoint accessed after the sleep;
it does not protect the removed VMA. Writer/control files independently pin
native module code, so this is not a demonstration of actual code retirement.

The unload summary is `created=32 freed=32 live=0 wrong_layout=0
reader_releases=32 dirty_releases=0 mappings_opened=32 mappings_closed=32
map_faults=32 map_stores=0 pages_allocated=96 pages_freed=96 gated_faults=32
timer_wakes=32 read_calls=32 read_errors=16 unmap_calls=32
closes_during_fault=16 pin_gets=16 pin_puts=16 retry_returns=16`.
All 32 client cases pass, PX1_EXIT=0 and module unload completes.

Final VMA disappearance cannot be a universal retirement condition for
original callbacks. A dropped-lock fault can retain a live original file
and execution frame, then ask the caller to find a possibly different
mapping. Rebinding entries does not finish that frame or make a saved VMA
pointer usable. This experiment excludes actual replacement mappings,
per-VMA user faults, signals, real I/O, simultaneous faults, memory pressure,
fork/exec, restart transformation, migration and code reclamation. Full
console, empty successful build output, filtered summary, tool versions and
derived ranges are compressed; commands.json records invocation. Raw stays
untracked and retained. Tiny temporary builds were removed; the existing
image was read in place. No whole-image batch ran.
