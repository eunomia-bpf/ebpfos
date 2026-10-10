# Native bulk user copy after source mapping replacement

The completed KVM run answers the question with actual destination bytes:
one successful copy retained original data and then read replacement data.
The transition occurred four bytes *before* the source page boundary in
all 32 cases. In 16 cases those four destination bytes had already been
written with original data while the fault slept; resumption overwrote them.

## Execution and retained evidence

Two small native-module KVM attempts ran on 2026-10-10:

| Attempt | Raw path | Committed extract | Outcome |
| --- | --- | --- | --- |
| a | `results/px1-mapping-retry-copy-20261010a/` | [failed-attempt.csv](failed-attempt.csv), 1 row, 216 bytes | First case stopped at a fixture assertion; PX1_EXIT=1; no completed row or module summary |
| b | `results/px1-mapping-retry-copy-20261010b/` | [measurements.csv](measurements.csv), 32 rows, 224 columns, 38,128 bytes | All cases completed; module unloaded; PX1_EXIT=0 |

Both paths retain `console.log.gz`, `build.log.gz`, `commands.json` and
`summary.txt.gz`. Attempt b also retains `compiler-qemu.txt.gz`,
`derived-ranges.json.gz` and `copy-assembly.txt.gz`. The latter is a host
objdump of the existing kernel copy helper object, not an execution trace.
Raw remains untracked. Summaries were compressed losslessly; no raw data
was deleted. Each extract is smaller than 1 MB and accompanies this analysis.

The runner built only this module and its C++ client, plus a tiny initramfs.
It read `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place and used
`qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 512`, serial console,
`panic=-1` and `kunit.enable=0`. Neither a whole-image compile/admission batch
nor a BPF load was run. Temporary module/client/initramfs files were removed.
Canonical IR, BTF and images were not copied.

The guest reports Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build `#63 SMP
PREEMPT_DYNAMIC`, dated 2026-10-03. It reports GCC 13.3.0
(`Ubuntu 13.3.0-6ubuntu2~24.04.1`) and GNU ld 2.42. The module/client build
used GCC/g++ 13.3.0; the host QEMU identifies itself as 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`). This is a pre-existing native test kernel
and an out-of-tree module, not product compiler or verifier evidence.

Attempt a rejected `cold-retry-calls-new-method`, an inherited assertion
requiring the replacement's *last* fault to carry FAULT_FLAG_TRIED and to
lack USER/VMA_LOCK. That attempt printed no buffer, fault count or flags;
its raw does not identify which conjunct failed. Its reported errno 9 is
stale from the fixture's deliberate F_GETFD/EBADF check, not a reported
user-copy error. The only client change before attempt b removed the
last-fault flag requirement while retaining the callback time check.
Attempt b independently shows why that flag requirement is unsound: cold
copies fault on both replacement pages and their last callback has flags
2580 without TRIED. No failed-attempt state or cleanup totals are inferred.

Attempt b's serial console contains a stack-depth diagnostic inside row
20. The extractor joins only the exact observed sequence between
`final_word_22=4008636142` and `final_word_23=4008636142` in its parsing view.
Every field/value exists in raw; the diagnostic remains there. Both attempts
contain a clocksource-watchdog remote-CPU read timeout. Attempt a also
reports an unstable tracing clock. Attempt b switches the timekeeping
clocksource to kvm-clock at boot time 0.991954 s and reports no later switch.
Neither raw contains WARNING, Oops or kernel BUG. Those checks do not prove
absence of races or memory corruption.

## Smallest setup

A C module exposes reader/writer descriptors for objects with two layouts.
Ring pages hold magic/view/page at byte offsets 0/4/8 and a 32-byte payload
at 12. Linear pages hold payload at 0 and page/view/magic at 32/36/40. Each
object has three separately allocated pages and a distinct fill byte
`0x20 + object_id`; page p uses that byte plus p. Its magic includes both
layout and object number, so original and replacement remain distinguishable
when their layouts match. Pages are immutable after creation.

The C++ client creates both objects, reserves nine PROT_NONE pages, and
maps the original's three pages into the middle of that owned reservation.
MAP_FIXED therefore replaces only fixture-owned space. It closes the
original reader descriptor, verifies EBADF, and reads/checks page zero to
prefault it. The creation task name selects the fixture layout; subsequent
operations deliberately use the other name. This is an object-dispatch
test selector, not an implemented per-process kernel view.

A second thread issues COPY_AT on the original writer. The module validates
a small request, fills its 96-byte destination with 0xee, then invokes one
native copy_from_user on source address `page_boundary - prefix` with
prefix 8 or 32 and suffix 64. The copy request itself is copied separately
from the client's resident stack; it is not the studied bulk input.

The original page-one fault captures its file, object and mm while its VMA
is usable. It takes get_file, drops mmap's read lock, signals a completion,
and sleeps. It never dereferences the old VMA after unlocking. Main's UNMAP
waits for entry and performs actual vm_munmap. INFO then shows no original
VMA, a still-live original reader endpoint/file pin, one completed page-zero
callback and an incomplete page-one callback. mincore reports ENOMEM for
the hole. Main installs the replacement file at the same address,
optionally prefaults all three pages, closes its reader descriptor, and
reads the still-blocked destination through INFO. The entry completion
orders prior destination stores before this inspection; main does not
release the fault until the snapshots and replacement setup finish.

RELEASE arms a hard hrtimer for 10 or 40 ms. It wakes the old callback,
which validates the original pinned file and original page magic, puts the
pin and returns VM_FAULT_RETRY. The native fault path re-finds the current
VMA. After COPY_AT returns, the client records the destination and both
objects' counters, unmaps the replacement, releases the reservation and
closes both writers. The writers independently retain common data and
native module code. This does not retire code or measure machine-frame
quiescence.

Two original layouts × same/opposite replacement layout × cold/prefaulted
replacement × 8/32-byte prefix × 10/40-ms hold give 32 cases. There is one
case per matrix cell, not a repeated latency benchmark.

## Measured bytes and callbacks

The CSV contains all 96 destination bytes at both observations as 24
little-endian u32 words each (`mid_word_0`…`mid_word_23` and
`final_word_0`…`final_word_23`). Its counts can be checked independently
against these bytes and the recorded object fill/magic/layout. Bytes after
the requested length retain 0xee.

| Original-page prefix | Cases | Destination while callback blocked | Destination after copy succeeds |
| --- | --- | --- | --- |
| 8 bytes | 16 | 8 original bytes, then 88 sentinels | 4 original bytes, then 68 replacement bytes, then 24 sentinels |
| 32 bytes | 16 | 28 original bytes, then 68 sentinels | 28 original bytes, then 68 replacement bytes |

All 32 bulk copies return zero uncopied bytes. All suffixes match the first
64 bytes of replacement page one, including its actual layout and magic.
All final buffers differ from both wholly original and wholly replacement
input. The deliberately proposed original-prefix/replacement-suffix buffer
also differs in four bytes: actual replacement data starts at prefix-4.
The 8-byte-prefix snapshots specifically establish an earlier destination
store that is later overwritten; this is stronger than observing only the
final mixture. Same/opposite layouts and cold/warm mappings all exhibit the
same boundary in this fixture.

Cold replacements each receive two callbacks, one on page one and one on
page zero, both after the original callback resumes. Their last fault flags
are 2580. Warm replacements each have three earlier prefault callbacks and
no additional callback during resumption; their last flags are 2644 and
their last-fault timestamp stays unchanged. Original gate flags are 2580;
its callback returns 1024 (VM_FAULT_RETRY). These per-object last fields do
not record every callback's order or flags. In particular, the CSV does
not claim a recorded first-replacement TRIED flag.

The byte pattern is consistent with the native x86 copy helper's fallback
in `kernel/arch/x86/lib/copy_user_64.S`: it writes an initial unaligned word,
aligns the destination, and continues with word copies that can overlap
that initial store and straddle a source page. The built helper object's
host disassembly is retained. CPU-selected alternatives and actual
instruction/register state were not recorded, so this remains a source-based
explanation, not a trace proving the selected path. A follow-up should vary
destination alignment directly. No universal four-byte boundary is claimed.

At the release timer and callback resumption the old object has zero VMAs,
one VMA close, one completed page-zero callback, one reader endpoint and
one file reference from the explicit pin. The callback validates old magic;
the copy's input comes from the current mapping. The original reader's
release occurs after callback end. Replacement readers release after their
final VMA close. Module-unload totals report 64 objects created/freed, 192
pages allocated/freed, 64 opens/closes and reader releases, 32 gates/wakes,
32 bulk copies, 32 old unmaps, 32 closes during an outstanding callback,
and 32 get_file/fput pairs and retry returns. There are 144 fault callbacks:
64 original, 32 cold-replacement and 48 warm-prefault callbacks. Live objects,
wrong-layout accesses, dirty releases, stores and short copies are zero.
The `run_*` CSV columns repeat this single module summary on each row;
never sum them across rows.

## Timings and limits

| Observation | Minimum | Maximum |
| --- | ---: | ---: |
| Original native vm_munmap body | 4.73 µs | 41.84 µs |
| Full UNMAP ioctl, including wait for fault entry | 18.66 µs | 106.614360 ms |
| Replacement fixed mmap | 2.59 µs | 13.93 µs |
| Bulk COPY_AT ioctl, 10-ms holds | 10.189950 ms | 14.101490 ms |
| Bulk COPY_AT ioctl, 40-ms holds | 40.180800 ms | 42.134650 ms |
| Timer delay from RELEASE, 10-ms holds | 10.024820 ms | 12.023800 ms |
| Timer delay from RELEASE, 40-ms holds | 40.025190 ms | 40.208370 ms |
| Replacement final munmap | 8.52 µs | 1.805280 ms |

Native body times use kernel ktime_get_ns; full ioctl/map/unmap durations
use guest CLOCK_MONOTONIC. Intentional sleeps, instrumentation, serial output
and shared-host scheduling affect them. The long UNMAP ioctl includes
waiting for the copy thread to enter its fault; it is not a 106-ms unmap
body. No cause is assigned to timing outliers. These ranges are observations,
not latency bounds, copy overhead estimates or benchmark rankings.

The experiment observes native x86-64 behavior with immutable file pages
and controlled address reuse, no signals, allocation failure, failed copy,
input write races or concurrent code retirement. It does not compile kernel
functions to eBPF or establish a runtime migration protocol. It shows the
runtime must distinguish keeping an old object alive from preserving one
operation's input: successful copy_from_user itself supplies no snapshot.
Restarting an entered operation from its beginning could choose a different
byte history; that requires separate Linux behavior evidence.
