# Short native user copies after source unmap during retry

The 32-case KVM fixture passed while all 32 studied copies returned short
counts. Both APIs reported prefix−d copied bytes for destination modulo-eight
offset d. Ordinary copy_from_user zeroed the remainder, overwriting up to
seven bytes stored earlier. __copy_from_user retained the blocked buffer;
in seven 8-byte-prefix cases this left original data beyond its reported
progress. This run records that discrepancy rather than inferring
byte history from a return count alone.

## Execution and retained evidence

The real KVM run on 2026-10-10 is
`results/px1-mapping-copy-short-20261010a/`. Its committed adjacent
[measurements.csv](measurements.csv) has 32 rows, 185 columns and 31,574
bytes, below 1 MB. It includes both 96-byte destination snapshots, API
selection, native returned counts, actual destination alignments, callback
and lifetime states, and timings. Only this one guest attempt ran.

Raw retains `console.log.gz`, `build.log.gz`, `commands.json`,
`summary.txt.gz`, `compiler-qemu.txt.gz`, `derived-ranges.json.gz` and
`copy-assembly.txt.gz`. Summaries were compressed losslessly. Raw remains
untracked and retained. The assembly file is a host disassembly of the
existing kernel helper object, not a guest instruction/register trace.

The unchanged tiny runner builds only this module, a static C++ client and
a small initramfs. It reads the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, using QEMU
`-enable-kvm -cpu host -smp 4 -m 512`, serial console, `panic=-1` and
`kunit.enable=0`. Temporary module/client/initramfs files were removed.
Canonical IR, BTF and images were not copied. No BPF program was loaded
and no whole-image compile/admission batch was run.

The guest identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build `#63 SMP
PREEMPT_DYNAMIC`, dated 2026-10-03, GCC 13.3.0
(`Ubuntu 13.3.0-6ubuntu2~24.04.1`) and GNU ld 2.42. Host module/client builds
use GCC/g++ 13.3.0. QEMU reports 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`). These are native test-kernel identities;
no product compiler or verifier result is claimed. Every row reports guest
boot_cpu_has(ERMS)=0 and boot_cpu_has(FSRM)=0.

The console contains PX1_CLIENT cases=32 status=pass, module-unload totals
and PX1_EXIT=0, with no WARNING, Oops or kernel BUG. A fixture ioctl returning
zero means its measurements were collected, not that its studied copy
succeeded: `copy_left` is positive in every row and the module records 32
short copies. Both APIs return an uncopied-byte count, not an EFAULT errno.
Their caller observes and checks that count. The dedicated ioctl error
columns are zero and are separate from native copy completion.

Three exact TSC notices interrupted row 7. The extractor joins only the
recorded numeric fragments in a parsing view, preserving raw:

- At 2.628188 s, the TSC-instability notice splits `final_word_9=4008636142`
  after `40`.
- At 2.630399 s, the CPU0/CPU2 cycle comparison splits `final_word_10`
  after `final_w`.
- At 2.632644 s, the watchdog notice splits `final_word_10=4008636142`
  before its final `2`.

No field is synthesized or row dropped. The log switches the timekeeping
clocksource to kvm-clock at 0.943528 s and reports no later switch; TSC
instability remains documented. No warning-string absence is promoted to
a memory-safety or race proof.

## Small setup

The C module creates immutable three-page objects. This run uses the ring
layout, with magic/view/page at offsets 0/4/8 and a 32-byte payload at 12.
Each object uses fill byte `0x20 + object_id`, plus page ordinal on later
pages, and a distinct magic including its layout and object number. The
client's creation task name selects the fixture layout. It changes that
name before later calls, which continue to use the original file operations.
This is a fixture selector, not an implemented per-process kernel view.

The C++ client reserves nine PROT_NONE pages and maps the original's three
pages into the middle of its own reservation. It closes the reader
descriptor, checks EBADF and reads/checks page zero to prefault it. One thread
issues COPY_AT on the writer with source beginning 8 or 32 bytes before the
page boundary and length 72 or 96. The destination is an 8-byte-aligned
103-byte kernel allocation plus requested offset 0…7, all initialized to
0xee. The module validates length and offset, checks access_ok, and calls
one of the two native copy APIs. The small ioctl request is copied separately
from the client's stack; it is not the studied bulk input.

An entered original page-one callback captures its file, object and mm,
takes get_file, drops mmap's read lock, signals a completion and sleeps.
It never dereferences the old VMA after unlock. Main's UNMAP waits for entry,
calls native vm_munmap over the three source pages and records its body time.
mincore confirms a hole with ENOMEM. Main inspects the still-blocked copy
buffer and original object through INFO. The entry completion orders earlier
destination stores before this observation. There is no replacement object
or mapping, and the copy stays blocked until main arms its 10-ms release
timer after the snapshot.

The timer observes zero original VMAs, one VMA close, one completed
page-zero callback, an incomplete page-one callback and one file reference
from the explicit pin. After wake, the callback validates the original
reader endpoint and page magic, puts the pin and returns VM_FAULT_RETRY.
The native caller retries address lookup against the hole and recovers its
copy through native exception handling. After joining it, main records the
actual return and final buffer, confirms the hole still exists, releases
the reservation and closes the writer. Writers independently retain common
data and native module code. No code was retired.

Eight destination offsets × two prefix lengths × two APIs give 32 cases,
one per matrix cell. `nozero=0` selects copy_from_user; `nozero=1` selects
__copy_from_user. Both run in ordinary task context and may fault/sleep;
this is not an inatomic or nofault-copy test. The client requires a short
count and correct object cleanup but does not require a particular byte
pattern. Extraction independently verifies the recorded bytes.

## Returned counts and stored bytes

The CSV carries the entire mid/final 96-byte destinations as 24 little-endian
u32 words each. The initial kernel allocation is filled with 0xee before
copy entry. Old fill bytes are nonzero and distinct from 0xee, so original
data, zero padding and untouched bytes are independently distinguishable.
Counts are validated against the byte arrays, not taken as their substitute.

For every API/prefix pair, destination offset d gives return 64+d and
reported copied count p−d:

| Destination modulo 8 | Cases | Uncopied count | Reported progress, p=8 | Reported progress, p=32 |
| --- | ---: | ---: | ---: | ---: |
| 0 | 4 | 64 | 8 | 32 |
| 1 | 4 | 65 | 7 | 31 |
| 2 | 4 | 66 | 6 | 30 |
| 3 | 4 | 67 | 5 | 29 |
| 4 | 4 | 68 | 4 | 28 |
| 5 | 4 | 69 | 3 | 27 |
| 6 | 4 | 70 | 2 | 26 |
| 7 | 4 | 71 | 1 | 25 |

The blocked p=8 buffer holds eight original bytes followed by sentinels,
regardless of alignment or API. The blocked p=32 buffer holds 32−d original
bytes followed by sentinels. The final result depends on the API:

| API / prefix | Cases | Original bytes retained | Bytes zeroed | Other requested bytes |
| --- | ---: | ---: | ---: | --- |
| copy_from_user / 8 | 8 | 8−d | 64+d | None |
| copy_from_user / 32 | 8 | 32−d | 64+d | None |
| __copy_from_user / 8 | 8 | 8 | 0 | 64 untouched sentinels |
| __copy_from_user / 32 | 8 | 32−d | 0 | 64+d untouched sentinels |

All 16 underscored copies leave their blocked buffer unchanged. The seven
unaligned p=8 cases retain d original bytes beyond their reported progress,
28 bytes across those cases. Ordinary copies overwrite those earlier stores
with zero in the corresponding p=8 cases. With p=32, ordinary copies zero
only bytes that were still sentinel when blocked. All bytes beyond requested
length remain sentinel; mid/final outside-range counts within the 103-byte
allocation are zero. Those guards are not a proof about arbitrary buffers.

The source `kernel/include/linux/uaccess.h` separates padding policy:
copy_from_user zeroes from `length - remaining` to the request end after a
short transfer, while __copy_from_user returns the raw count without padding.
The header's generic raw-copy comment also describes an unmodified tail past
the reported copied prefix. The seven underscored p=8 cases here leave
previously written original bytes in that region, where the pre-call value
was sentinel. This controlled whole-source-unmap race therefore exposes a
discrepancy between that simple returned-prefix interpretation and this
native image's actual destination history. Do not erase it by inferring
bytes from the comment or count. This prototype makes no universal claim
about all kernels or concurrent-copy API guarantees and changes neither
kernel nor product code.

The source-supported explanation matches the earlier alignment control.
With ERMS/FSRM absent, the native x86 helper uses its word path for these
lengths: an initial word store is followed by destination realignment and
possibly overlapping word loads. A later fault may leave the instruction's
remaining count larger than the number of untouched destination bytes.
Native copy_from_user's padding then zeros the reported remainder, whereas
__copy_from_user preserves existing stores. The host disassembly is retained;
actual guest instruction/register state is not traced. That explanation
and the formula above are bounded to this setup, not an architecture-wide
progress rule.

## Lifetimes, timings and limits

Original callbacks validate original file state with zero VMAs at resume;
reader releases occur after callback end and VMA closes occurred while one
callback was outstanding. Each object has two recorded callbacks: the
prefaulted page-zero callback and gated page-one callback. Retry against the
hole never invokes another fixture callback. Gate flags are 2580 and callback
return is 1024 (VM_FAULT_RETRY). The remaining hole is checked after copy
completion. File pins protect reader endpoints; they do not keep mappings
installed or make user copies succeed.

Unload reports 32 objects created/freed, 96 pages allocated/freed, 32 VMA
opens/closes and reader releases, 64 callbacks, 32 gates/wakes, 32 studied
copies, 32 short-copy results, 32 original unmaps, 32 closes while a callback
is outstanding, and 32 get_file/fput pairs and retry returns. Live objects,
wrong layouts, dirty releases and page stores are zero. The repeated `run_*`
CSV columns are one unload summary, not per-row quantities to sum.

| Instrumented observation | Minimum | Maximum |
| --- | ---: | ---: |
| Native vm_munmap body | 6.46 µs | 345.88 µs |
| Full UNMAP ioctl, including wait for callback entry | 75.43 µs | 84.008710 ms |
| Bulk COPY_AT ioctl, including 10-ms hold | 10.158730 ms | 11.122510 ms |
| Release timer delay | 10.024390 ms | 10.131170 ms |
| Callback's recorded wait | 10.131470 ms | 11.101360 ms |

Kernel body timestamps use ktime_get_ns; full-call durations use guest
CLOCK_MONOTONIC. Row 1's long UNMAP ioctl includes waiting for callback entry;
its duration is not the native unmap-body duration. Scheduling outliers and
TSC notices remain recorded without an assigned cause. Intentional waits,
instrumentation, shared-host scheduling and serial output affect these
observations; they are not latency bounds or API overhead comparisons.

The experiment tests native short copies with controlled source unmap,
immutable pages and no signals, replacement mapping, allocation failure or
code reclamation. It does not establish a component restart protocol,
compiler correctness, BPF admission or an upstream kernel fix. It shows
why restart/rollback evidence must retain actual bytes, returned progress
and padding policy separately: a stopped operation can have stores that
later disappear, or stores that survive beyond its reported progress.
