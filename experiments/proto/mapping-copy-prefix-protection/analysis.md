# Access permission changes native prefix recovery without removing its owners

All 64 KVM fixture cases passed and every bulk copy was short. For source
prefix p and destination offset d modulo eight, readable controls returned
64 uncopied bytes, whereas PROT_NONE cases returned 64+d. The protected page
still existed, mincore reported it resident and two VMAs retained the original
reader after callback return. The permission change affected copy recovery
without releasing those mapping owners.

## Execution and retained evidence

The one real KVM attempt on 2026-10-10 is
`results/px1-mapping-copy-prefix-protection-20261010a/`. Its adjacent committed
[measurements.csv](measurements.csv) contains 64 rows, 296 columns and
95,173 bytes, below 1 MB. It retains three complete 96-byte destination
snapshots, actual remaining counts, source verification after permission
restoration, edge residency/permissions/offsets, callback/file ownership and
native timings. Repeated run_* columns are one unload summary, not per-row
quantities to sum.

Raw retains console.log.gz, build.log.gz, commands.json, summary.txt.gz,
compiler-qemu.txt.gz, derived-ranges.json.gz and copy-assembly.txt.gz,
48,183 bytes together. Summary compression was lossless; all raw remains
compressed, untracked and retained. The assembly is host disassembly of the
existing helper object, not a guest instruction/register trace.

The unchanged small runner builds only this native C module, static C++17
client and tiny initramfs. It reads the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place. QEMU uses
-enable-kvm -cpu host -smp 4 -m 512, serial console, panic=-1 and
kunit.enable=0. Temporary builds were removed. Canonical IR, BTF and images
were not copied. No BPF load or whole-image compile/admission batch ran.

The guest reports Linux 7.1.8-00269-gb809cfaaf37b-dirty, build #63 SMP
PREEMPT_DYNAMIC, dated 2026-10-03, GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1) and GNU ld 2.42. Host module/client compilers
are GCC/g++ 13.3.0; QEMU is 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). Every row reports boot_cpu_has(ERMS)=0 and
boot_cpu_has(FSRM)=0. These describe the native setup, not a product compiler
or verifier result.

The console records PX1_CLIENT cases=64 status=pass, unload totals and
PX1_EXIT=0, with no WARNING, Oops or kernel BUG. Each measurement ioctl
returns zero to report collection success; its native copy_left remains
positive. Native user-copy APIs return uncopied-byte counts, not an EFAULT
errno. The client observes these counts separately from ioctl errors.

Five exact serial insertions are joined only in the extractor's parsing view:

- At 1.253191 s, an input-device notice splits row 0's old_final_last_close_pgoff
  key after old_final_las.
- At 2.382564 s, a watchdog remote-CPU read-timeout notice splits row 8's
  protect_end_ns=1946217859 into numeric fragments 194 and 6217859.
- At 5.382546 s, a TSC-instability notice splits row 27's initial_closes key
  after init.
- At 5.383368 s, the CPU1/CPU0 cycle comparison splits initial_faults after ini.
- At 5.383368 s, the TSC-watchdog notice splits initial_fault_view after in.

No value is inferred, no row is dropped, and the original notices and field
fragments remain in raw. The log switches to kvm-clock at 0.584433 s and
reports no later clocksource switch. All outliers remain recorded without
attributing their cause. Warning absence is not a race or memory-safety proof.

## Small setup and permission observation

This uses the middle-page removal from the
[surviving-prefix control](../mapping-copy-surviving-prefix/README.md).
The native module creates immutable three-page objects in the fixture's ring
layout. Original byte 0x20+object_id fills page zero except for its header
near the start; the studied prefix is at the page's end. The client creation
task name selects the fixture layout. Its later task-name change leaves
calls on the original file methods; this is a fixture selector, not a kernel
view implementation. No source contents or type layouts change in this run.

Main reserves nine PROT_NONE pages and maps the source into its middle three
pages, shared and read-only. It closes the reader descriptor, checks EBADF
and prefaults/verifies page zero. One worker enters COPY_AT with length p+64,
starting p bytes before the source boundary, where p=8 or 32. The native
destination is an aligned 103-byte buffer plus d=0…7, initially filled with
0xee. The module validates bounds, checks access_ok and executes exactly one
copy_from_user or __copy_from_user bulk call. Both can sleep in ordinary task
context; neither is a nofault/inatomic operation. The small ioctl requests
are separately copied from the client's resident stack.

The page-one callback captures its original file/object/mm, takes get_file,
drops mmap's read lock, signals entry and sleeps. It does not access the VMA
after unlock. Main waits for entry and calls native vm_munmap over page one,
splitting the original VMA into two one-page edges. mincore across all three
pages returns ENOMEM from the hole. Individual checks report page zero
resident and page two mapped but nonresident. Main records the blocked
96-byte destination through INFO before changing permissions.

It calls mprotect on the complete, already one-page prefix VMA: PROT_READ
in controls, PROT_NONE in protected cases. Thus both halves execute the same
syscall shape, but the controls preserve existing read permission. There is
no additional VMA split from this operation. The client reads /proc/self/maps
after unmap, after protection, after copy completion and after restoration.
Every edge has one page; its file-page offsets are 0 and 2. CSV perms bits
are read=1, write=2, execute=4, shared=8: page zero changes from 9 (r--s) to
8 (---s) in protected cases, while page two remains 9. The client also records
mincore after protection: page zero is still resident, including PROT_NONE.
These permission bits and residency observations answer different questions.

The second destination snapshot remains byte-identical to the first, with
the worker still blocked. Only then does main arm a 10-ms wake timer. The
original callback validates its pinned file/layout/magic, puts its explicit
pin and returns VM_FAULT_RETRY. Native retry encounters the page-one hole;
its exception recovery may then try earlier bytes. After join, main records
the native return, final buffer, edge permissions and residency.

Main restores PROT_READ on page zero in both halves, verifies its original
header and every studied source-prefix byte, and checks the completed copy
buffer remains unchanged. Reader ownership persists through this restoration.
It then unmaps both remaining edges, records final reader release and closes
the writer. PROT_NONE pages are not dereferenced from userspace before their
read permission is restored.

Two permission modes × eight destination offsets × two prefix lengths ×
two APIs give 64 cases, one per cell. The client requires a short native count,
controlled permissions, unchanged blocked snapshots and correct lifetime/
ordering, but does not prescribe the final byte formula. Extraction separately
checks the formula against all saved destination words.

## Returned counts and byte history

The CSV stores mid/post/final destinations as 24 little-endian u32 words
each. Before wake, both permission modes have eight original bytes when p=8,
or 32−d original bytes when p=32, with the rest sentinel. Protecting the
source changes no already stored destination byte while the callback sleeps.

| Offset d | Cases | Readable: uncopied | PROT_NONE: uncopied | Readable progress, p=8 / 32 | PROT_NONE progress, p=8 / 32 |
| --- | ---: | ---: | ---: | --- | --- |
| 0 | 8 | 64 | 64 | 8 / 32 | 8 / 32 |
| 1 | 8 | 64 | 65 | 8 / 32 | 7 / 31 |
| 2 | 8 | 64 | 66 | 8 / 32 | 6 / 30 |
| 3 | 8 | 64 | 67 | 8 / 32 | 5 / 29 |
| 4 | 8 | 64 | 68 | 8 / 32 | 4 / 28 |
| 5 | 8 | 64 | 69 | 8 / 32 | 3 / 27 |
| 6 | 8 | 64 | 70 | 8 / 32 | 2 / 26 |
| 7 | 8 | 64 | 71 | 8 / 32 | 1 / 25 |

Readable controls finish the full p-byte original prefix. Ordinary
copy_from_user zeroes the following 64 bytes; __copy_from_user leaves those
64 bytes sentinel. Protected ordinary copies keep p−d original bytes and
zero 64+d. In seven unaligned p=8 ordinary cases, that padding erases d
original bytes already stored before the fault, 28 bytes together.
Protected underscored copies leave their blocked destinations unchanged.
Seven unaligned p=8 underscored cases therefore keep d original bytes beyond
reported progress, another 28 bytes together. The p=32 protected cases never
finish their last d prefix bytes. Outside-request sentinels within the
instrumented allocation stay intact; those guards are not a general bounds
proof. Permission restoration changes neither completed return nor buffer.

The protected byte/count pattern matches
[whole-source unmap](../mapping-copy-short/README.md), although its ownership
state differs: page zero here remains mapped and resident. The generic
raw-copy header's simple reported-prefix interpretation still does not
describe the earlier stores retained beyond progress in those seven
underscored cases. This run retains that discrepancy without claiming a
universal API correction.

The existing x86 length≥64 word path in
`kernel/arch/x86/lib/copy_user_64.S` stores an initial word, realigns the
destination and uses rep movsq. On exception its byte tail can begin d bytes
before the source boundary. A readable resident prefix lets that tail finish
those earlier bytes; PROT_NONE blocks them. `access_error` in
`kernel/arch/x86/mm/fault.c` rejects inaccessible VMAs before invoking their
fault method. mincore in `kernel/mm/mincore.c` records residency separately
from a permission to read. Ordinary padding versus underscored preservation
comes from `kernel/include/linux/uaccess.h`. These source paths, observed
features and retained host disassembly explain the measured pattern; no
guest instruction/register trace or rule for other CPU paths is claimed.

## Retained owners, timings and limits

In every case, the first unmap leaves two VMAs, three opens and one close.
Protection and restoration add no opens/closes. The timer and resumed
callback observe three reader-file references: two VMA references plus the
explicit pin. After callback return the pin is gone, but one reader endpoint
and two VMAs persist, with reader_release_ns still zero. Final cleanup closes
both edges and releases the reader after the final close, with zero VMAs and
three balanced closes. Permissions neither unregister original fault/close
methods nor remove their file owners. VMA close and final file release are
separate events, including deferred fput task work.

Each object has only two recorded callbacks: prefaulted page zero and gated
page one. Permission-denied byte recovery does not invoke another original
fault method. Restored page-zero reads also require no additional callback.
Page two never faults. Gate flags are 2580 and retry return is 1024. Unload
records 64 objects created/freed, 192 pages allocated/freed, 192 VMA opens/
closes, 128 callbacks, 64 reader releases, gates/wakes, copies/short copies,
native unmaps, closes during an outstanding callback, get_file/fput pairs
and retry returns. Live objects, wrong layouts, dirty releases and payload
stores are zero.

| Instrumented observation | PROT_READ control: min–max | PROT_NONE: min–max |
| --- | --- | --- |
| Prefix mprotect syscall | 1.14–4.23 µs | 6.29–14.02 µs |
| Restore PROT_READ syscall | 1.26–5.89 µs | 2.57–12.39 µs |
| Native middle-page unmap body | 6.22–58.63 µs | 6.70–38.24 µs |
| Full UNMAP ioctl, including entry wait | 0.070140–81.808870 ms | 0.084040–106.557810 ms |
| Bulk COPY_AT ioctl, including 10-ms hold | 10.254800–14.948810 ms | 10.306130–13.015920 ms |
| Release timer delay | 10.023450–10.266980 ms | 10.027810–11.738320 ms |
| Final edge unmap and reader release | 12.05–140.84 µs | 12.16–79.03 µs |

Native body times use ktime_get_ns; full calls and protection timestamps use
guest CLOCK_MONOTONIC. The long UNMAP ioctls include waiting for callback
entry; they are distinct from native unmap bodies. PROT_READ controls preserve
existing permissions, whereas PROT_NONE changes access and translations.
These instrumented durations measure different work under scheduling and
serial activity. They provide no latency bound or general overhead ratio;
outliers and TSC notices were not rerun away.

Native writers and the control descriptor independently retain module code;
writers retain common object storage until close. No code was retired. This
run studies permission changes on an immutable native object, with no new
component, layout migration, source mutation, entry replay, signal, BPF load
or compiler lowering. It shows why a switching runtime must distinguish
mapping residency, access policy, partial-copy state and actual owners.
