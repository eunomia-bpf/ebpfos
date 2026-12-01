# Native short-copy recovery after partial source unmap

Keeping the earlier source page mapped changed every unaligned copy's
remaining count from 64+d to 64, where d is the destination's offset modulo
eight. Recovery completed the earlier prefix even though the next source
page was a hole. The surviving edge mappings also kept the original reader
alive after the sleeping callback returned. All 64 KVM cases passed; all
64 bulk copies were short.

## Execution and evidence

The one real KVM attempt on 2026-10-10 is
`results/px1-mapping-copy-surviving-prefix-20261010a/`. The adjacent committed
[measurements.csv](measurements.csv) contains 64 rows, 213 columns and
67,380 bytes, below 1 MB. It retains removal shape, alignment, API selection,
actual remaining counts, two complete 96-byte destinations, edge mincore
results, original ownership at each stage and timings. The extractor checks
bytes against the snapshots and counts against bytes. No cases were dropped
and no serial-row reconstruction was needed.

Raw retains console.log.gz, build.log.gz, commands.json, summary.txt.gz,
compiler-qemu.txt.gz, derived-ranges.json.gz and copy-assembly.txt.gz,
40,128 bytes together. Summary compression preserves its contents. Raw
remains untracked and retained. The assembly is host disassembly of the
existing kernel helper object; it is a diagnostic, not a guest instruction
or register trace.

The unchanged small runner builds this native C module and a static C++17
client, plus a tiny initramfs. It reads the existing image
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, using QEMU
-enable-kvm -cpu host -smp 4 -m 512, serial console, panic=-1 and
kunit.enable=0. Temporary builds were removed. Canonical IR, BTF and images
were not copied. No BPF load or whole-image compile/admission batch ran.

The guest reports Linux 7.1.8-00269-gb809cfaaf37b-dirty, build #63 SMP
PREEMPT_DYNAMIC, dated 2026-10-03, GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1) and GNU ld 2.42. The host module/client
compilers are GCC/g++ 13.3.0; QEMU is 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). Every row reports boot_cpu_has(ERMS)=0 and
boot_cpu_has(FSRM)=0. These are native test-kernel identities, not product
compiler or verifier results.

The console records PX1_CLIENT cases=64 status=pass, unload totals and
PX1_EXIT=0, with no WARNING, Oops or kernel BUG. At 4.153822 s it records a
clocksource watchdog remote-CPU read timeout. It switches to kvm-clock at
5.556118 s and reports no later switch. All timing outliers remain in CSV.
Other workstreams' guests were running on the shared host during this attempt;
the timings are observations under that load, without an assigned cause.
No absence of warnings is promoted to a race or memory-safety proof.

The measurement ioctl returns zero when it collected a result. This is
separate from the native bulk copy's uncopied-byte count: copy_left is
positive in all 64 rows, and unload records 64 short copies. Neither API's
remaining count is an EFAULT errno. The fixture observes that count rather
than accepting the request as fully copied.

## Small setup and ordering

The module creates immutable three-page objects in the fixture's ring
layout. Each page contains a layout/object magic, page ordinal and payload;
its other bytes use fill 0x20+object_id+page_ordinal. The client prefaults
and verifies original page zero, so the bytes near its end are known. The
creation task name selects the layout; main changes that name before later
calls, which still use the original file methods. This is a fixture selector,
not an implemented per-process kernel view.

The client reserves nine PROT_NONE pages and installs the source in the
middle three, then closes its reader descriptor and checks EBADF. A worker
copies p+64 bytes starting p bytes before the first source-page boundary,
with p=8 or 32. Its kernel destination is an aligned 103-byte buffer plus
offset d=0…7, initialized to 0xee. The module checks access_ok and selects
ordinary copy_from_user or non-padding __copy_from_user. Both execute in
ordinary task context and may sleep; this is not a nofault/inatomic test.
The small ioctl request is separately copied from the client's stack.

The page-one callback captures its file, object and mm before dropping the
mmap read lock. It takes get_file, signals entry and sleeps. It never accesses
the original VMA after unlock. Main's UNMAP waits for entry and calls native
vm_munmap over either all three pages or only page one. Both variants leave
a hole; mincore over all three pages fails with ENOMEM. The partial variant
also confirms page zero still mapped/resident and page two mapped/nonresident,
both while the copy is blocked and after it finishes. Its per-page CSV
resident values are 1 and 0. Whole-removal per-page mincore fails with ENOMEM;
resident=255 is the client's explicit unavailable-value marker, not a returned
residency bit.

Main records the blocked destination and ownership before arming a 10-ms
timer. The entry completion orders earlier stores before that snapshot.
After wake the original callback validates its file endpoint, layout and
magic, puts its explicit pin and returns VM_FAULT_RETRY. Native retry then
finds the hole and invokes its existing copy exception recovery. There is
no replacement mapping and no page-one success. After join, main records
the actual return, final buffer and edge mappings. It then munmaps the full
three-page source range, records final reader release, frees the reservation
and closes the writer.

Two removal shapes × eight offsets × two APIs × two prefix lengths give
64 cells, one per cell. The client requires a short count, ownership/order
and destination bounds, but does not prescribe the precise byte pattern
or returned short count. Extraction verifies the observed formula. The
whole-source half is the control for the previous
[mapping-copy-short](../mapping-copy-short/README.md) result in this same run.

## Returned counts and destination history

The full blocked/final buffers are 24 little-endian u32 words per stage.
The source fill, zero and 0xee sentinel are distinct in every case. Before
wake, both removal shapes and both APIs have the same pattern: p=8 holds
eight original bytes; p=32 holds 32−d original bytes. The rest is sentinel.

| Destination offset d | Cases | Whole removal: uncopied | Middle removal: uncopied | Whole: progress p=8 / 32 | Middle: progress p=8 / 32 |
| --- | ---: | ---: | ---: | --- | --- |
| 0 | 8 | 64 | 64 | 8 / 32 | 8 / 32 |
| 1 | 8 | 65 | 64 | 7 / 31 | 8 / 32 |
| 2 | 8 | 66 | 64 | 6 / 30 | 8 / 32 |
| 3 | 8 | 67 | 64 | 5 / 29 | 8 / 32 |
| 4 | 8 | 68 | 64 | 4 / 28 | 8 / 32 |
| 5 | 8 | 69 | 64 | 3 / 27 | 8 / 32 |
| 6 | 8 | 70 | 64 | 2 / 26 | 8 / 32 |
| 7 | 8 | 71 | 64 | 1 / 25 | 8 / 32 |

All 32 partial-removal final buffers retain exactly p original prefix bytes.
Ordinary copy_from_user zeroes the following 64 bytes; __copy_from_user leaves
those bytes sentinel. In the fourteen unaligned p=32 partial-removal cases,
the prefix gains d original bytes after wake, 56 bytes together across both
APIs. In p=8 cases it already held all eight original bytes before wake;
unchanged bytes do not reveal whether identical stores were repeated.

Whole removal reproduces the earlier control: ordinary copy_from_user
keeps p−d original bytes and zeroes 64+d, erasing d previously stored bytes
when p=8. __copy_from_user leaves the blocked buffer unchanged. Its seven
unaligned p=8 whole-removal cases retain d original bytes beyond reported
progress, 28 bytes together. Partial removal has zero original bytes past
reported progress and zero original bytes erased by padding. Every byte
outside the requested copy, within the instrumented allocation, remains
sentinel. Those guards do not prove arbitrary buffer safety.

The source `kernel/include/linux/uaccess.h` defines the padding distinction:
copy_from_user zeroes the reported remainder, whereas __copy_from_user does
not. `kernel/arch/x86/include/asm/uaccess_64.h` selects rep_movs_alternative
when FSRM is absent. In `kernel/arch/x86/lib/copy_user_64.S`, the length≥64
non-ERMS path stores an initial word, advances to destination alignment and
runs rep movsq. An exception reconstructs its remaining-byte count and
attempts a byte tail from the faulting word's source position. This can begin
d bytes before the source page boundary. With the earlier page removed,
that tail cannot read even those bytes. Keeping it mapped allows that tail
to finish the earlier prefix before failing at the page-one hole.

This is a source/disassembly-supported explanation consistent with the
measured features, bytes and counts. No guest instruction/register trace
was collected, and no universal architecture/API rule is claimed. The
whole-removal control's discrepancy between reported progress and retained
stores is preserved honestly rather than inferred away from header comments.

## Surviving owners and cleanup

| Observation | Whole removal, 32 cases | Middle removal, 32 cases |
| --- | --- | --- |
| After first unmap: VMAs / opens / closes | 0 / 1 / 1 | 2 / 3 / 1 |
| Timer and callback: file references | 1 explicit pin | 2 VMA refs + 1 explicit pin |
| After callback/copy: reader endpoints / VMAs | 0 / 0 | 1 / 2 |
| Reader release at that point | Recorded after callback end | Not yet; timestamp 0 |
| After final cleanup: VMAs / opens / closes | 0 / 1 / 1 | 0 / 3 / 3 |
| Final reader release: VMAs / closes | 0 / 1 | 0 / 3 |

Partial unmap splits the original VMA twice and closes the removed middle
VMA, whose pgoff/pages are 1/1. Its two surviving one-page VMAs remain owners
after the explicit callback pin is put. Final cleanup closes both; its last
close has pgoff/pages 2/1 and observes both callbacks completed. Reader release
follows that final close. Whole-removal reader release follows callback end;
its VMA close occurred while only the prefault callback was complete.
A VMA close and final file release are separate events, including deferred
fput task work. Neither is by itself proof that native code is reclaimable.

Each object records only two callbacks: prefaulted page zero and gated page
one. Page two never faults; byte recovery uses resident page zero and never
invokes another original callback. Gate flags are 2580; callback return is
1024 (VM_FAULT_RETRY). Unload totals are 64 objects created/freed, 192 pages
allocated/freed, 128 VMA opens/closes, 128 callbacks, 64 reader releases,
64 gates/wakes, copies/short copies, native unmaps, closes during an outstanding
callback, get_file/fput pairs and retry returns. Live objects, wrong layouts,
dirty releases and page stores are zero. Repeated run_* columns describe
one unload summary; do not sum them over rows.

## Timings and limits

| Instrumented observation | Whole removal: min–max | Middle removal: min–max |
| --- | --- | --- |
| Native vm_munmap body | 5.40–16.50 µs | 6.57–27.65 µs |
| Full UNMAP ioctl, including entry wait | 0.150690–9.366030 ms | 0.133370–15.744360 ms |
| Bulk COPY_AT ioctl, including intentional hold | 10.200890–23.943580 ms | 10.190970–32.866090 ms |
| Release timer delay | 10.036580–12.922440 ms | 10.035380–19.208510 ms |
| Callback's recorded wait | 10.186850–23.930110 ms | 10.180850–32.847230 ms |
| Final source munmap, including reader release | 0.930–1726.870 µs | 12.760–2606.760 µs |

Whole-removal final munmap visits an already empty source range and releases
no reader; partial-removal final munmap closes the retained edge mappings.
These durations measure different work. Kernel body times use ktime_get_ns;
full calls use guest CLOCK_MONOTONIC. Entry waits, timer scheduling, shared
host load and instrumentation affect the measurements. They establish no
latency bound or API overhead comparison; outliers were not rerun away.

Writers and the control descriptor independently retain native module code;
writers retain common data until their final close. No code was retired,
and completing a fault does not prove that all mapping methods have lost
owners. The experiment uses immutable pages and tests no signals, writes,
replacement object, migration failure, component switch, BPF admission or
compiler lowering. It isolates two native behaviors a future restart or
rollback protocol must preserve: recovery can still read an earlier page,
and surviving mappings can retain the original file after the callback ends.
