# A sleeping file fault delays unmap and original VMA close

All 32 native KVM cases pass. In sixteen cold cases, unmap begins while an
original file fault sleeps holding mmap's read lock. A kernel timer sees one
reader/VMA, no close and no completed fault before releasing that sleep.
Every cold fault completes before original VMA close, which precedes unmap
return. Sixteen warm controls read prefaulted pages before unmap and have no
sleeping fault. No original layout is confused with the opposite task view;
all original values read successfully. All allocations and pages are freed.

The only run created by this step is
[`results/px1-mapping-sleeping-fault-20261010a/`](../../../../../results/px1-mapping-sleeping-fault-20261010a).
The adjacent [CSV](measurements.csv) has 32 rows, 78 columns and 8,924 bytes
with LF endings. Eighteen repeated `run_*` columns contain the single module
unload summary; do not sum them. Extraction checks the complete field order,
case matrix, original methods/offsets, reader/VMA/fault counters, timer
snapshots, timestamp order and differences, native read verdicts, unmapped
holes and final release counts. Every field comes from compressed console.

A CPU 3 clocksource watchdog timeout at 2.420817 seconds interrupts row 29
between `sec` and `ond_page_faults=1`. The extractor joins only that exact
recorded pair in its CRLF-normalized parsing view. Both fragments and all
values exist in raw; no value is inferred. Raw remains unchanged including
the diagnostic. The filtered summary misses continuation-only lines and is
not the extraction source. The guest also records ordinary out-of-tree
module taint and stack-depth messages. There is no client failure, WARNING,
Oops or kernel BUG. No rerun was made to clean console or timing outliers.

Only a native Linux C module and static C++17 client were built. QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) booted the existing image with KVM, four
vCPUs and 512 MiB. The guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, SMP PREEMPT_DYNAMIC, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. This workstream changed no test-kernel source. No eBPF,
verifier admission, component replacement, migration or code retirement ran.

The fixture has a reader file, writer file, common allocation and three
separately allocated zeroed pages. Ring and linear objects place common
state at different offsets. Ring pages put magic at byte 0, view at 4,
ordinal at 8 and 32 payload bytes at 12; linear pages put payload at 0,
ordinal at 32, view at 36 and magic at 40. Original layout-specific
mmap/open/close/fault wrappers remain bound to the original object. Task
comm chooses layout at creation, then stays opposite. Fault selects the
original page using vmf->pgoff. The read-only shared mapping has VM_DONTEXPAND
and VM_DONTDUMP, with an explicit open recorded at initial mmap. Writer
and control files independently pin native module code; the writer retains
the allocation and pages for inspection after unmap. Last endpoint release
synchronously cancels the timer before freeing allocation/pages.

The matrix is two layouts × cold/prefaulted pages × read page 0/2 × requested
10/40 ms hold × two repetitions, in that order. Warm controls check original
headers and all 96 payload bytes before closing the reader descriptor;
cold cases leave all pages untouched. F_GETFD confirms the reader descriptor
is EBADF. Initial inspection sees one retained reader/VMA, one open and no
close. Warm cases have three original faults, cold cases none.

After ARM, a client thread invokes the writer's READ_AT ioctl. Native
get_user reads the original page's magic at byte 0 or 40. In cold cases the
original fault records flags, offset and entry time, signals entry, and
waits on a completion before supplying its page. The unmapper thread invokes
UNMAP. Its native wrapper waits for cold fault entry, with a five-second
timeout, records unmap_begin_ns, arms a hard hrtimer and calls vm_munmap.
That timer records reader/VMA/close/completed-fault counts, records wake_ns
and releases the callback. Thus release does not depend on a userspace task
taking a page fault while a competing mmap writer waits. Warm controls join
the reader before starting unmap and arm no timer.

The native fault returns zero normally, supplying a page with get_page. It
never drops mmap's read lock, returns VM_FAULT_RETRY or uses userfaultfd.
It records fault_end_ns immediately after waking and increments
fault_completed immediately before its return. The close callback records
close_ns and the completed-fault count. The wrapper records unmap_end_ns
after vm_munmap returns. All sixteen cold rows satisfy:

`fault_begin <= unmap_begin < timer_wake <= fault_end <= close <= unmap_end`.

At every timer wake: readers=1, vmas=1, closes=0, completed=0. At close,
completed equals the one cold fault or three warm faults. Completion counters
alone do not prove that the callback's machine frame has returned. The
source's locking discipline explains the close ordering for this path;
this fixture never attempts to reclaim original code.

| Page state | Requested release delay | Cases | Native unmap body | Client unmap ioctl |
|---|---:|---:|---|---|
| Cold | 10 ms | 8 | 10.132500–10.305990 ms | 10.138280–51.627260 ms |
| Cold | 40 ms | 8 | 40.182370–42.800560 ms | 40.193660–66.864340 ms |
| Prefaulted | 10 ms, timer unused | 8 | 9.280–27.300 µs | 13.460–40.920 µs |
| Prefaulted | 40 ms, timer unused | 8 | 5.650–64.670 µs | 8.930–169.680 µs |

Native body timing runs from just before arming the timer through helper
return; it excludes waiting for the fault's entry. Client ioctl timing uses
CLOCK_MONOTONIC around the full call, including that handoff. Actual timer
wake delays are 10.025370–10.054720 ms and 40.025290–40.055810 ms. Time
inside the fault gate is 10.111220–38.027430 ms or 40.098970–66.805750 ms;
it includes time before the unmapper starts its timer. These different spans
must not be treated as the same pause or as timer overruns. Cold fault-entry
to unmap-begin gaps range from 9.130 µs to 27.954450 ms. Timer wake to
fault-end spans range from 30.890 to 105.410 µs. Fault-end to close spans
range from 41.700 µs to 2.721660 ms, retaining the long case 22. No cause for
these scheduling and instrumentation outliers is attributed.

Cold READ_AT elapsed times are 10.137210–38.058600 ms for 10 ms delays and
40.134740–66.842330 ms for 40 ms delays. Warm reads take 1.390–7.350 µs;
warm prefault/validation takes 3.660–10.900 µs. These fixture times include
instrumentation and scheduling. Warm reads finish before unmap, so they are
controls rather than measurements of overlapping resident reads. They are
not ordinary call cost, pure lock cost, a layout ranking or latency bounds.

Every read succeeds in this run and returns original magic. The client and
extractor also permit a cold EFAULT: once the fault handler releases its lock
and returns,
unmap could remove the translation before the get_user instruction retries.
Native get_user has exception fixup, making that outcome safe. This run did
not observe it or measure its probability. Each cold mapping faults only
the selected page; warm mappings fault all three. After unmap, mincore sees
ENOMEM over all three pages; inspection sees zero reader/VMA holders, one
balanced open/close, original fault view, no stores, and both ioctls done.
The original reader release snapshot sees zero VMAs and one close. Writer
close then frees the allocation and pages.

Local [`x86 fault handling`](../../../../../kernel/arch/x86/mm/fault.c) routes
kernel-mode get_user faults past the per-VMA fast path to lock_mmap.
[`lock_mm_and_find_vma`](../../../../../kernel/mm/mmap_lock.c) obtains mmap's read
lock; normal handling releases it after handle_mm_fault. All recorded cold
flags are 2580 (`0xa14`): ALLOW_RETRY, KILLABLE, INTERRUPTIBLE and
ORIG_PTE_VALID, with neither USER nor VMA_LOCK. These flags are observations
of this path, not a statement that all file faults use the same locking.

[`vm_munmap and the syscall`](../../../../../kernel/mm/mmap.c) both call
__vm_munmap in [`VMA teardown`](../../../../../kernel/mm/vma.c), which first takes
mmap_write_lock_killable. The helper passes unlock=false, while the syscall
passes true. That Boolean controls lock downgrade/release during teardown,
not whether lock acquisition is killable: the helper retains the write
lock through cleanup, while the syscall can downgrade it after detachment.
remove_vma invokes original close before fput of the retained file. We
measure the exported helper wrapped in an ioctl, not the munmap syscall's
full cost or its different cleanup locking. No signal behavior is tested.

The unload summary is `created=32 freed=32 live=0 wrong_layout=0
reader_releases=32 dirty_releases=0 mappings_opened=32 mappings_closed=32
map_faults=64 map_stores=0 pages_allocated=96 pages_freed=96 gated_faults=16
timer_wakes=16 read_calls=32 read_errors=0 unmap_calls=32 early_closes=0`.
The client reports 32 passed cases, PX1_EXIT=0 and successful module unload.

The runtime lesson is narrow: sleeping under a layout/lifetime lock extends
the caller's old-state use and can block teardown. Closing a descriptor or
rebinding a published entry does not unwind that frame. A restart needs to
preserve the outstanding fault and lock semantics. This fixture excludes
lock-dropping retry faults, per-VMA user-mode faults, simultaneous faults,
signals, memory pressure, userfaultfd, fork/exec, migration and actual
retirement. Full console, empty successful build output, filtered summary,
tool versions and derived ranges are compressed; commands.json records the
invocations. Raw stays untracked and retained. Tiny temporary builds were
removed and the existing image was read in place. No whole-image batch ran.
