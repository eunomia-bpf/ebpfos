# Prefix rebinding during the second sleeping native fault

The single real KVM run
[`results/px1-mapping-copy-second-rebind-20261010a/`](../../../../../results/px1-mapping-copy-second-rebind-20261010a)
executed this directory's native kernel module and static C++ client.
[measurements.csv](measurements.csv), committed beside this analysis, has
56 rows, 448 columns and 130,177 bytes. The guest reports
`PX1_CLIENT cases=56 status=pass`, `PX1_EXIT=0` and balanced module totals.
No BPF program was loaded. This prototype measures native wait, copy and
mapping behavior; it does not establish verifier admission, code retirement,
a component replacement, a BTF migration or a per-process kernel.

The [previous prototype](../mapping-copy-double-fault/README.md) removed page
zero during its later sleeping recovery fault. Native copies then returned
`64 + destination offset` uncopied bytes. Here the client replaces that
page with a new file and different layout before releasing the second
callback, while page one remains a hole. The question is whether recovery
reads that replacement and completes the source prefix, despite the sleeping
callback retaining its original owner.

The matrix compares nonresident and prefaulted replacements, destination
offsets 1–7 modulo eight, source prefixes 8/32 bytes and ordinary/underscored
copy APIs. Each of the 56 cases allocates an original object and a replacement.
Offset zero is omitted because the earlier refault run found no native
page-zero recovery callback there. ERMS/FSRM and signals are not varied.

Each original object has three independently held physical pages and a
three-page read-only shared mapping. Its page layout places magic, view and
page fields before a 32-byte payload. The replacement places payload before
those fields, and its allocation also places its containing magic differently.
Distinct object IDs, magic and payload fill bytes detect using the wrong
owner or layout. At the page-zero suffix actually copied, both layouts have
their respective object's fill byte. Selecting a layout from the task name
is solely a fixture mechanism; actual methods remain bound to their files.

The reader descriptor is closed and verified EBADF after original mmap.
A user read prefaults page zero before arming. The bulk source range begins
8 or 32 bytes before page one's boundary, extends 64 bytes into page one,
and copies to an aligned 103-byte allocation displaced by the selected
offset. That destination starts filled with 0xEE. A separate thread performs
one `copy_from_user` or `__copy_from_user`, exposing its return count through
INFO after the ioctl completes.

The first page-one fault captures its original file/owner/mm, takes a file
pin, drops mmap's read lock and waits. Main's UNMAP ioctl waits for entry,
removes page one, then applies MADV_DONTNEED to page zero. The client captures
the blocked destination, surviving owners and nonresident prefix before
starting a 10-ms wake timer. The callback resumes with its original owner,
puts that first pin and returns VM_FAULT_RETRY without reusing the old VMA.
Native exception recovery then accesses page zero, entering its later fault
method with a fresh fault context. That callback takes its own file pin,
unlocks mmap and sleeps using separate completion/timer/state storage.

Main's second UNMAP waits for this later entry and removes both remaining
old mappings. While the second callback still sleeps, the client creates a
new view-two object and maps only its page zero at the old page-zero address
with MAP_FIXED. The module accepts one- or three-page mappings at offset zero;
no other mmap or fault behavior changed from the earlier fixture. The new
reader descriptor is closed and verified EBADF too. No VMA for page one or
two is installed. All replacement pages initially have no translation;
in the prefaulted half, a user read checks the new layout's header/payload
and makes page zero resident before release. The other half performs no
source read before copy completion.

After recording replacement residency and the unchanged blocked destination,
main starts another 10-ms timer. The second callback resumes against the
original view-one reader and magic, puts its second pin and returns
VM_FAULT_RETRY. Native retry sees the replacement at that address. The client
joins the bulk-copy thread and records original/replacement faults and bytes
before its verification read. Verification checks the new layout and every
byte of the mapped source prefix, then final unmap/endpoint cleanup runs.
The allocation's two timers are canceled before freeing it.

| Observation | Nonresident replacement | Prefaulted replacement |
|---|---:|---:|
| Cases | 28 | 28 |
| First wake: original reader / VMAs / file references | 1 / 2 / 3 | 1 / 2 / 3 |
| Second wake: original reader / VMAs / file references | 1 / 0 / 1 | 1 / 0 / 1 |
| Original active explicit pins at second wake | 1 | 1 |
| Original valid owner/magic at both resumed callbacks | 28 | 28 |
| Replacement faults before second release | 0 | 1 per case |
| Replacement native faults during retry | 1 per case | 0 |
| Replacement page zero resident after copy | 28 | 28 |
| Extra replacement verification faults | 0 | 0 |

Both sleeping callbacks had flags 2580 and returned 1024 (VM_FAULT_RETRY).
Their recorded owner remained view one despite the client's view-two selector
and replacement. At the second wake there were zero original VMAs and one
reference to the original reader file: the entered callback's pin. The new
VMA retained a different reader file and did not retain the original. The
original reader released 5.19–33.02 µs after the second callback's end marker;
its release saw zero VMAs and three closes. The replacement reader remained
alive through its one VMA until final cleanup.

All 28 nonresident replacements entered the new view-two fault method with
flags 2612: TRIED is added to the original 2580 flags. USER remains absent.
Those entries occurred 2.13–27.21 µs after the original second callback's
recorded end and before the original reader release timestamp. This interval
includes original validation, fput, return and native address retry; it is
not a fault-body latency measurement. The original callback's pin and the
new address-lookup owner are distinct. Flags alone do not determine the owner.

The 28 prefaulted replacements each had one earlier user fault with flags
2644, adding USER to 2580. That translation satisfied later native recovery
without another callback. Both residency choices therefore produced identical
copy bytes with different callback-entry histories. The later verification
read added no fault in either group. Original counts were always two page-zero
entries, one page-one entry and no page-two entry: initial prefault plus the
two sleeping callbacks.

Let `p` be the requested prefix, `d` the destination offset and `L=p+64`.
All first-sleep, second-sleep and after-rebind blocked snapshots were identical.
Their first 8 bytes were original for `p=8`; their first `32-d` bytes were
original for `p=32`; all other bytes were sentinel. In every final buffer,
the first `p-d` bytes were original and the next `d` bytes were replacement.
Ordinary copies followed that prefix with 64 zeroes. Underscored copies kept
64 sentinels. Every copy returned 64 uncopied bytes, reporting the entire
`p`-byte prefix. The 96-byte snapshots and all outside-range guards confirm
these formulas, not merely summary byte counts.

| Native copy observation | 8-byte prefix, 28 cases | 32-byte prefix, 28 cases |
|---|---:|---:|
| Prefix bytes read from the replacement | 112 | 112 |
| Already stored original bytes overwritten by replacement | 112 | 0 |
| Sentinels filled with replacement prefix bytes | 0 | 112 |
| Previously stored original bytes erased by zero padding | 0 | 0 |
| Original bytes retained beyond reported progress | 0 | 0 |

All 56 prefixes therefore contain both owners' bytes. The pin kept the
entered original callback valid while the address changed; it did not force
later user-buffer reads to use that original file. Rebinding restored the
last `d` prefix reads that failed in the previous unmapped control. This is
observable behavior of user copying with concurrent mapping changes, not a
struct migration or a demonstrated violation of function-epoch switching.
An entry-level wait restart must preserve Linux's stores and partial progress
without inventing a snapshot of an unstable user buffer.

The explanation is supported by the measured flags, times, owners and full
buffers together with local Linux source. The
[x86 copy source](../../../../../kernel/arch/x86/lib/copy_user_64.S) stores an initial
word, aligns the destination and performs word copies. Its word-copy fault
recovery starts byte copying from the faulting word's source, which can be
`d` bytes before page one's boundary. After page one's retry fails, that byte
read enters page zero. The
[x86 page-fault handler](../../../../../kernel/arch/x86/mm/fault.c) adds TRIED and
repeats current address lookup after the second callback returns RETRY.
Nonresident replacement methods return their held page normally, accepting
that valid TRIED entry; they are never armed to sleep. The
[copy wrapper](../../../../../kernel/include/linux/uaccess.h) pads the ordinary
copy's uncopied suffix. No guest instruction/register trace was taken.

| Timing in one guest | Nonresident replacement | Prefaulted replacement |
|---|---:|---:|
| MADV_DONTNEED syscall, µs | 4.91–15.84 | 5.62–105.45 |
| First unmap body, µs | 6.60–42.73 | 7.12–62.81 |
| Second unmap body, µs | 5.51–104.63 | 5.63–49.18 |
| Replacement mmap syscall, µs | 2.95–34.10 | 2.94–93.12 |
| Replacement prefault/header check, µs | No read | 2.05–8.64 |
| First callback wait, ms | 10.172970–12.344130 | 10.152890–10.473800 |
| Second callback wait, ms | 10.164680–12.498760 | 10.141640–12.606120 |
| Full bulk-copy ioctl, ms | 20.397800–22.826230 | 20.334040–23.071410 |

Both timers were requested for 10 ms. First/second wake delays were
10.025450–11.613200 / 10.028020–10.113780 ms for nonresident replacements,
and 10.023360–10.077730 / 10.023700–11.880700 ms for prefaulted replacements.
Wait timings include main-thread work and wake scheduling. Second UNMAP
ioctls include the first sleep while waiting for later entry; their body
measurements exclude that wait. First UNMAP ioctls ranged up to 35.819590 ms
(row 52) and include waiting for the bulk-copy thread's initial entry. Native
copy ioctl timing starts in that thread. These scheduling outliers are kept;
measurements are bounded observations, not a latency guarantee.

Module totals were 112 allocated/freed objects and clean reader releases,
336 allocated/freed pages, 224 VMA opens/closes, 224 mapping faults,
112 sleeping callbacks/wakes/retry returns, 112 unmap calls, 112 pin gets/puts
and 56 short copies. The 224 faults comprise 56 original user prefaults,
112 original sleeping callbacks and 56 replacement entries (28 native,
28 user). The 168 closes with incomplete faults were the original three
pages removed in each case. Live objects, wrong layouts, dirty releases
and mapping stores were zero. Final cleanup removed each replacement's one
VMA without any extra source fault.

The guest identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP
PREEMPT_DYNAMIC`, built October 3 with GCC `13.3.0` (Ubuntu
`13.3.0-6ubuntu2~24.04.1`) and GNU ld `2.42`. Host GCC/G++ are the same
version; QEMU is `8.2.2` (Debian `1:8.2.2+ds-0ubuntu1.18`). The unchanged
[small prototype runner](../../runtime/rcu-function-switch/run.py) used KVM, host CPU,
four CPUs and 512 MiB; the static C++17 client used O2, pthread and
Wall/Wextra/Werror. Every row reports ERMS/FSRM absent. Existing image/object
files were read in place; no canonical IR, BTF or image was copied, and no
kernel or product file was changed by this workstream.

The console switched to kvm-clock at 0.763949 s. It reported a watchdog CPU
read timeout at 2.420346 s and TSC instability/inter-CPU skew at
7.420215–7.421097 s; no later clocksource switch was reported. Six kernel
serial insertions split rows 0, 3, 23 and 55. They comprise mouse enumeration,
the watchdog timeout, three TSC notices and a final task-stack-depth notice.
The extractor rejoins only those exact observed fragments in a parsing view;
raw retains every message and fragment. No timing outlier or notice is hidden.

Raw contains `console.log.gz`, `summary.txt.gz`, `build.log.gz`,
`commands.json.gz`, `compiler-qemu.txt.gz`, `derived-ranges.json.gz` and
`copy-assembly.txt.gz`, totaling 69,402 bytes. The last is host disassembly
of the existing copy object, a diagnostic rather than guest execution tracing.
Derived ranges come from the committed CSV. The runner removed temporary
module/client/initramfs builds; gzip replaced text representations losslessly.
All compressed raw remains untracked and retained. This analysis and CSV
cover the only results directory created for the prototype.

[extract.py](extract.py) independently verifies the matrix, all four buffer
snapshots, original/replacement owners, faults, flags, residency, times and
module totals. Re-extraction reproduced identical CSV bytes; local links,
raw gzip integrity and scoped whitespace checks passed. Callback completion
counters and end markers precede fput/return and do not establish machine-code
quiescence. Native writer/module references kept allocation/code resident.
The [lesson](../../../../../archive/lessons/faulting-mapping-copies.md#px1-mapping-copy-second-rebind) records
these ownership and user-copy obligations; LS owns the lesson index.
