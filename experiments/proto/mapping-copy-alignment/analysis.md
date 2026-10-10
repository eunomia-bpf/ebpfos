# Destination alignment during native user-copy retry

All 32 KVM cases completed with zero uncopied bytes. If the source-page
prefix has length p and the measured kernel destination address modulo eight
is d, the final destination retains p−d original bytes and then contains
64+d replacement bytes. For an 8-byte prefix, all eight original bytes were
already present while blocked; retry overwrote its last d bytes. The earlier
[mapping-retry-copy](../mapping-retry-copy/README.md) four-byte boundary is
therefore not an invariant of native retry.

## Execution evidence

The real native-module KVM run on 2026-10-10 is
`results/px1-mapping-copy-alignment-20261010a/`. Its adjacent committed
[measurements.csv](measurements.csv) has 32 rows, 230 columns and 38,555 bytes,
well below 1 MB. It contains both complete 96-byte destination observations,
measured destination alignments, callback/lifetime counts, feature values
and timings. No failed attempt or additional guest run was created.

Raw retains `console.log.gz`, `build.log.gz`, `commands.json`,
`summary.txt.gz`, `compiler-qemu.txt.gz`, `derived-ranges.json.gz` and
`copy-assembly.txt.gz`. The summary was compressed losslessly. Raw remains
untracked and retained. The assembly file is a host disassembly of the
existing kernel copy-helper object; it is a diagnostic, not an instruction
trace of the guest.

The unchanged tiny runner built only this prototype's module and C++ client
plus a small initramfs. It read the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place and used QEMU
with `-enable-kvm -cpu host -smp 4 -m 512`, serial console, `panic=-1` and
`kunit.enable=0`. Temporary module/client/initramfs files were removed. No
canonical IR, BTF or image was copied. No BPF program was loaded and no
whole-image compile/admission batch ran.

The guest reports Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build `#63 SMP
PREEMPT_DYNAMIC`, dated 2026-10-03, GCC 13.3.0
(`Ubuntu 13.3.0-6ubuntu2~24.04.1`) and GNU ld 2.42. The module/client builds
used GCC/g++ 13.3.0. Host QEMU reports 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`). These are native test-kernel identities,
not product compiler or verifier identities. Every recorded INFO observation
reports guest boot_cpu_has(ERMS)=0 and boot_cpu_has(FSRM)=0.

The console reports the complete 32-case client pass, module-unload totals
and PX1_EXIT=0. It contains no WARNING, Oops or kernel BUG. It does contain
a watchdog remote-CPU read timeout and TSC-instability diagnostics. The
extractor repairs only three exact insertion sites in a parsing view, without
changing raw:

- Row 6: `[    3.159671] clocksource: Watchdog remote CPU 3 read timed out`
  splits `timer_readers=1` after `timer_re`.
- Row 15: `[    4.159606] clocksource: Marking clocksource tsc unstable due to inter CPU skew`
  splits `final_word_23=1094795585` after `109`.
- Row 15: the CPU1/CPU0 cycle comparison and TSC-watchdog notice at
  `[    4.160503]` split `old_done_readers=0` after `old_done`.

All fragments and values exist in raw; no row is dropped or synthesized.
The boot log switches timekeeping to kvm-clock at 1.132846 s and records no
later clocksource switch. Timing outliers and clock diagnostics remain in
the evidence. Absence of warning strings is not a race or reclamation proof.

## Small setup and observed state

The fixture retains the prior retry protocol and varies only the studied
copy destination and matrix scope. A C module creates immutable three-page
objects with distinct fill bytes and two layouts. Original ring pages have
magic/view/page at offsets 0/4/8 and payload at 12; replacement linear pages
have payload at zero and page/view/magic at 32/36/40. Page p uses fill byte
`0x20 + object_id + p`; each magic includes its object number and layout.
The creation task name selects fixture layout, while later operations use
the replacement's name. This is not an implemented per-process kernel view.

A C++ client owns a nine-page PROT_NONE reservation and maps the original's
three pages into its middle. Fixed mappings therefore replace only owned
fixture space. It closes the original reader descriptor, checks EBADF,
reads/checks original page zero, and arms a page-one retry gate. One thread
issues COPY_AT on the original writer. The module validates length ≤96 and
offset ≤7, sets all 103 destination-allocation bytes to 0xee, and calls native
copy_from_user once on the studied source range. The destination is an
explicitly 8-byte-aligned buffer plus the requested offset; INFO reports
its actual address modulo eight. The small request is copied separately
from the client's stack, not from the studied file mapping.

The input begins 8 or 32 bytes before the page boundary and includes 64
bytes of page one. The original fault captures its file, object and mm,
takes get_file, drops mmap's read lock, signals entry and sleeps. It never
uses the old VMA after unlocking. Main's UNMAP waits for entry and calls
native vm_munmap. mincore then confirms a hole with ENOMEM. Main installs
the distinct replacement mapping at the same address, optionally reads and
checks all its pages, closes its reader descriptor, and records INFO from
both objects. The old callback remains blocked; the entry completion orders
earlier destination stores before inspection.

Only after that snapshot does RELEASE arm a 10-ms hard hrtimer. The old
callback validates its original pinned reader and original page magic,
puts its file pin and returns VM_FAULT_RETRY. The caller then looks up the
current mapping. The client joins the copy, records both objects and all
96 destination bytes, unmaps the replacement, releases the reservation and
closes the writers. Writer references independently retain common data and
native module code, so no actual code retirement is claimed.

The 32 cases are eight offsets × two original-prefix lengths × two
replacement states (cold or prefaulted), one case per cell. Original layout
is ring, replacement is linear, and the hold is always 10 ms; the previous
prototype already varied layout relation and hold length. The client does
not require a particular byte mixture to pass. Extraction independently
reconstructs bytes and validates the pattern actually observed.

## Alignment results

Both observations retain all 96 destination bytes as 24 little-endian u32
words (`mid_word_0`…`mid_word_23`, `final_word_0`…`final_word_23`). Other
columns record disagreement with all-original, all-replacement and proposed
whole-prefix-original/whole-suffix-replacement buffers. The actual byte
arrays, not those aggregate disagreements alone, establish the transition.

| Destination modulo 8 | Cases | Original bytes retained, p=8 | Original bytes retained, p=32 | Original-prefix bytes replaced | Cold replacement callbacks |
| --- | ---: | ---: | ---: | ---: | --- |
| 0 | 4 | 8 | 32 | 0 | Page one only |
| 1 | 4 | 7 | 31 | 1 | Pages zero and one |
| 2 | 4 | 6 | 30 | 2 | Pages zero and one |
| 3 | 4 | 5 | 29 | 3 | Pages zero and one |
| 4 | 4 | 4 | 28 | 4 | Pages zero and one |
| 5 | 4 | 3 | 27 | 5 | Pages zero and one |
| 6 | 4 | 2 | 26 | 6 | Pages zero and one |
| 7 | 4 | 1 | 25 | 7 | Pages zero and one |

Every final suffix matches replacement page one, including its header at
its replacement layout's offsets. Replacement data also occupies the last
d bytes before that page. Bytes beyond the requested 72-byte range remain
0xee. All 32 completed copies contain both original and replacement data.

In all 16 p=8 snapshots, eight original bytes were already stored and all
later destination bytes remained sentinel. Resumption overwrites d of those
original stores for unaligned destinations. In all 16 p=32 snapshots,
32−d original bytes were stored; every following byte was still sentinel.
The final copy keeps that earlier prefix and fills the rest from the
replacement. Cold/warm replacement state does not change either byte pattern.
INFO's `outside_bad` checks only the 103-byte fixture allocation outside the
requested write range; both mid/final values are zero throughout. These
sentinels do not establish safety for arbitrary addresses or lengths.

Cold aligned copies each cause one replacement callback with last flags
2612, including FAULT_FLAG_TRIED. Cold unaligned copies each cause two
replacement callbacks, one per page zero/one; their last flags are 2580
without TRIED. Per-object last fields do not trace each callback's order
or flags. Warm replacements have three prefault callbacks with last flags
2644 and an unchanged last-fault timestamp after resumption: no additional
replacement callback is needed. Original gated faults have flags 2580 and
return 1024 (VM_FAULT_RETRY).

The observed dependence on destination modulo eight, plus the guest's zero
ERMS/FSRM feature values, supports the native word-copy explanation. In
`kernel/arch/x86/include/asm/uaccess_64.h`, absent FSRM selects the alternate
helper. Its source `kernel/arch/x86/lib/copy_user_64.S` uses the word path
without ERMS for these lengths: store an initial word, align the destination,
then use word copies. That realignment can overlap the initial store and
make a word load straddle the source page boundary. A resumed load can then
read replacement bytes on either side of that boundary. Existing helper
object disassembly is retained, but the guest's instruction/register state
was not traced; this is source-supported explanation, not a universal
boundary rule for other CPUs, copy lengths or implementations.

## Lifetimes, totals and timings

Each old object has no remaining VMA when its release timer wakes, but its
original reader file remains pinned. It has one closed VMA and one completed
page-zero callback while page one's callback is outstanding. At resumption
it validates original file/magic, then drops the pin. The reader release
happens after callback end. Replacement reader releases follow their actual
final VMA closes. These observations distinguish object retention from
current source-address lookup and copy-buffer history.

Module-unload totals record 64 objects created/freed, 192 pages
allocated/freed, 64 VMA opens/closes and reader releases, 32 gates/wakes,
32 bulk copies, 32 original unmaps, 32 closes during an outstanding callback,
and 32 file get/put pairs and retry returns. Fault callbacks total 142:
64 original, 30 cold replacement (two aligned cases ×1 plus fourteen
unaligned cases ×2), and 48 warm prefault. Live objects, wrong layouts,
dirty releases, page stores and short copies are zero. The `run_*` CSV
columns repeat this one module summary on every row; do not sum them.

| Instrumented observation | Minimum | Maximum |
| --- | ---: | ---: |
| Original native vm_munmap body | 6.11 µs | 50.85 µs |
| Full UNMAP ioctl, including wait for callback entry | 72.92 µs | 105.130730 ms |
| Replacement fixed mmap | 2.83 µs | 12.78 µs |
| Bulk COPY_AT ioctl, including 10-ms hold | 10.134690 ms | 10.319290 ms |
| Release timer delay | 10.022400 ms | 10.113330 ms |
| Replacement final munmap | 8.42 µs | 37.10 µs |

Native-body timestamps use ktime_get_ns; full-call/map durations use guest
CLOCK_MONOTONIC. Row 1's 105.130730-ms UNMAP ioctl includes waiting for the
copy thread to reach its fault; the native unmap body is separately measured.
No cause is assigned to scheduling outliers. Intentional waits,
instrumentation, shared-host scheduling and serial output affect the times.
These are not latency bounds or a ranking of alignment costs.

This controlled native experiment tests successful copies of immutable file
pages with address reuse. It does not test failed copies, signals, source
writes, code reclamation, BPF admission or compiler lowering equivalence.
For component restart, it shows that a stopped copy's existing destination
stores are not an immutable prefix. A runtime or adapter cannot infer one
fixed byte history from a successful copy or a page-boundary fault alone.
Whether a proposed transformation preserves Linux's allowed behavior still
requires its own semantics argument and differential evidence.
