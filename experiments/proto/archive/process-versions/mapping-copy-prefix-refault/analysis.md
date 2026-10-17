# Discarding a prefix translation adds original fault entries during copy recovery

All 64 KVM cases passed, with every native copy returning 64 uncopied bytes
and retaining its entire original source prefix. Nonetheless, discarding
page zero's translation added an original fault-method entry during recovery
in 28 unaligned cases. Four aligned discarded cases added no recovery fault;
the separate verification read later faulted them back in. Controls added
neither. Equal final bytes and counts did not identify these callback paths.

## Execution and retained evidence

The one real KVM attempt on 2026-10-10 is
`results/px1-mapping-copy-prefix-refault-20261010a/`. The adjacent committed
[measurements.csv](measurements.csv) has 64 rows, 314 columns and 101,246 bytes,
below 1 MB. It retains three complete 96-byte destinations, actual remaining
counts, advice selection, edge residency/permissions/offsets, original
callback counts before and after verification, last-fault flags/timestamps,
file ownership and timings. Repeated run_* columns are one unload summary,
not per-row values to sum.

Raw retains console.log.gz, build.log.gz, commands.json, summary.txt.gz,
compiler-qemu.txt.gz, derived-ranges.json.gz and copy-assembly.txt.gz,
52,152 bytes together. Summary compression was lossless; all raw remains
compressed, untracked and retained. The assembly is host disassembly of the
existing helper object, not a guest instruction/register trace.

The unchanged small runner builds only the native C module, static C++17
client and tiny initramfs. It reads the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, with QEMU
-enable-kvm -cpu host -smp 4 -m 512, serial console, panic=-1 and
kunit.enable=0. Temporary builds were removed. Canonical IR, BTF and images
were not copied. No BPF load or whole-image compile/admission batch ran.

The guest reports Linux 7.1.8-00269-gb809cfaaf37b-dirty, build #63 SMP
PREEMPT_DYNAMIC, dated 2026-10-03, GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1) and GNU ld 2.42. Host module/client compilers
are GCC/g++ 13.3.0; QEMU is 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). Every row reports boot_cpu_has(ERMS)=0 and
boot_cpu_has(FSRM)=0. These identify the native setup; no product compiler
or stock-verifier admission result is claimed.

The console records PX1_CLIENT cases=64 status=pass, unload totals and
PX1_EXIT=0, with no WARNING, Oops or kernel BUG. The successful measurement
ioctl is separate from its bulk-copy result: copy_left=64 in every row.
Native user-copy APIs return remaining-byte counts, not an EFAULT errno.

At 3.101399 s a watchdog remote-CPU read-timeout notice interrupts row 5's
mid_word_13=4008636142 after numeric fragment 4008636, with 142 after the
notice. The extractor joins exactly those recorded fragments in its parsing
view. Raw retains the notice; no value is inferred and no row is dropped.
The clocksource switches to kvm-clock at 0.913198 s with no later reported
switch. Timing outliers remain without an assigned cause. Warning absence
is not a memory-safety or race proof.

## Small setup and separating recovery from later reads

This follows the
[prefix-protection experiment](../mapping-copy-prefix-protection/README.md)
but leaves both edge mappings readable. The module creates immutable
three-page objects in its ring layout. Byte 0x20+object_id fills page zero,
except for its header near the beginning; the studied prefix is at the end.
The module owns the physical pages independently of user translations and
returns those same held pages from its ordinary fault method. Thus removing
a translation does not destroy this fixture's source contents. This is not
an anonymous private mapping whose discard implies zero-filled replacement.

Main's creation task name selects the original layout, and its later name
change leaves calls on the original file methods. The name is only a fixture
selector, not a kernel view implementation. Main reserves nine PROT_NONE
pages, maps the source into the middle three read-only/shared, closes its
reader descriptor and checks EBADF. It prefaults/verifies page zero.

A worker copies p+64 bytes starting p bytes before the boundary, with p=8
or 32 and destination offset d=0…7 within an aligned 103-byte kernel buffer
initially filled with 0xee. The module validates bounds and access_ok and
executes exactly one copy_from_user or __copy_from_user bulk call. These
can sleep in ordinary task context; neither is an inatomic/nofault copy.
Small ioctl requests are separately copied from the client's resident stack.

Page one's callback captures its original file/object/mm, takes get_file,
drops mmap's read lock, signals entry and sleeps, without touching the old
VMA after unlock. Main waits for entry and uses native vm_munmap to remove
page one. That splits the original mapping into two one-page edge VMAs.
mincore over all three pages reports ENOMEM from the hole; individual edge
checks report page zero resident and page two nonresident. Main snapshots
the blocked destination before advising page zero.

The advice is MADV_NORMAL in controls or MADV_DONTNEED in discarded cases.
Both invoke native madvise on the same complete one-page VMA. Afterwards
page zero is resident in controls and nonresident in all discarded cases.
/proc/self/maps still reports one-page edges at file-page offsets 0 and 2,
with read/shared permissions throughout. CSV perms bits are read=1, write=2,
execute=4 and shared=8, so both edges remain 9 (r--s). Advice adds no VMA
opens/closes. The second destination snapshot remains identical to the first;
the worker is still blocked. Main then arms a 10-ms timer.

The page-one callback wakes, validates its original file/layout/magic, puts
its explicit pin and returns VM_FAULT_RETRY. Native retry encounters the
missing page one and continues its existing copy exception recovery. Page
zero's ordinary callback returns a held page without sleeping or dropping
the mmap lock. The fixture's retry-flag preconditions apply only to sleeping
page one; normal page-zero faults accept their ordinary flags. This keeps
a diagnostic restriction from prescribing how the newly studied fault runs.
The observed new native page-zero faults in fact have the same untried
flags as the gated kernel-copy fault.

After worker join, main collects INFO, edge mincore results and map metadata
before dereferencing page zero again. These checks do not demand-load its
bytes. Only then does a separately timed verification read check the source
header and every studied prefix byte. Main records another INFO/residency
snapshot afterwards and requires the completed copy buffer stay unchanged.
Final unmap closes both edges, releases the reader and lets writer close
free the object. Capturing pre-verification state prevents the verification
read from being counted as recovery.

Two advice modes × eight offsets × two prefixes × two APIs give 64 cells,
one per cell. The client requires advice's residency effect, bounds, owners,
ordering and a short native count, while accepting a range of completed
fault counts and residency after copy. It does not prescribe the final
byte formula or number of recovery faults. Extraction independently checks
those observed results.

## Fault entries and final bytes

| Cases | Count | Page-zero residency after advice / copy | Extra copy faults | Extra verification faults | Total callbacks after verification |
| --- | ---: | --- | ---: | ---: | ---: |
| MADV_NORMAL, all offsets | 32 | 1 / 1 | 0 | 0 | 2 per object |
| MADV_DONTNEED, d=0 | 4 | 0 / 0 | 0 | 1 per object | 3 per object |
| MADV_DONTNEED, d=1…7 | 28 | 0 / 1 | 1 per object | 0 | 3 per object |

Every object initially has a prefaulted page-zero callback and the gated
page-one callback. In each discarded unaligned case, the copy adds one
page-zero callback after the recorded page-one end and before verification
begins. Its final pre-verification page-zero count is two, total count three,
and page zero is resident again. In discarded aligned cases the copy leaves
those counts at one/two and page zero nonresident; only the verification
read raises them. Page one is never supplied and page two never faults.

Initial user prefault flags are 2644. The gated fault and new kernel-copy
page-zero faults have flags 2580. The later user verification faults in the
four aligned discarded cases have flags 2644. In the current
`kernel/include/linux/mm_types.h`, these differ by FAULT_FLAG_USER (64).
Both include ALLOW_RETRY, KILLABLE, INTERRUPTIBLE and ORIG_PTE_VALID; neither
has FAULT_FLAG_TRIED (32) or VMA_LOCK (4096). The recovery fault therefore
records a fresh untried fault context rather than inheriting the earlier
page-one retry's TRIED state. These flags describe this run, not all faults
or signal behavior. Last-fault timestamps and per-page counts are retained
alongside them.

The complete destinations have identical formulas in both advice modes:
mid/post contain eight original bytes when p=8, or 32−d when p=32, with the
rest sentinel. Final contains p original bytes. Ordinary copy_from_user
zeroes the following 64 bytes; __copy_from_user leaves those 64 sentinel.
Bytes beyond requested length stay sentinel. No earlier original bytes are
zeroed or retained beyond reported progress. The instrumented outside-range
guards remain intact; those guards are not a general memory-safety proof.
All source header/prefix checks pass and later verification changes no
completed-copy byte.

`madvise_dontneed_single_vma` in `kernel/mm/madvise.c` zaps translations
without removing these VMAs. The existing non-ERMS length≥64 word-copy path
in `kernel/arch/x86/lib/copy_user_64.S` stores an initial word, realigns the
destination and uses rep movsq. Its exception tail can begin d bytes before
the source boundary. When d>0, those earlier bytes require page zero again;
a discarded translation triggers the original method to return its held
page. At d=0 the tail begins at the page-one hole and needs no earlier read.
Source, features, byte results and the measured additional callback support
that explanation; no guest instruction/register trace or universal rule for
other CPU paths is claimed.

## Ownership, timings and limits

At timer wake and page-one resume the original reader file has three
references: two VMAs and one explicit pin. After copy completion the pin is
gone, while one reader endpoint and two VMAs remain. The ordinary recovery
fault uses the retained original VMA/file methods. The same owners also allow
the later user verification faults in the aligned discarded cases. Reader
release occurs only after final edge unmap, with zero VMAs and three balanced
opens/closes per object. VMA close and final file release are separate events,
including deferred fput task work. Finishing one entered callback is not the
same event as preventing later entries through those retained methods.

Unload reports 64 objects created/freed, 192 pages allocated/freed, 192 VMA
opens/closes, 160 callbacks, 64 reader releases, gates/wakes, copies/short
copies, native unmaps, closes during an outstanding callback, get_file/fput
pairs and retry returns. The 160 callbacks are 64 prefaults + 64 gated faults
+ 28 native recovery faults + four verification faults. Live objects, wrong
layouts, dirty releases and payload stores are zero. The explicit pin only
covers the sleeping page-one callback; ordinary page-zero faults do not take
another fixture pin.

| Instrumented observation | MADV_NORMAL: min–max | MADV_DONTNEED: min–max |
| --- | --- | --- |
| Prefix advice syscall | 1.14–370.95 µs | 3.34–9.49 µs |
| Native middle-page unmap body | 6.64–36.33 µs | 5.93–26.66 µs |
| Full UNMAP ioctl, including entry wait | 0.119930–0.568040 ms | 0.107800–0.436380 ms |
| Bulk COPY_AT ioctl, including 10-ms hold | 10.241570–12.337930 ms | 10.279780–10.522610 ms |
| Release timer delay | 10.025990–10.121930 ms | 10.029090–10.130940 ms |
| Separate source verification read | 0.25–0.83 µs | 0.25–7.91 µs |
| Final edge unmap and reader release | 8.07–31.27 µs | 8.07–37.34 µs |

The 28 recovery-fault entry timestamps are 5.63–18.24 µs after the recorded
page-one end. That end is recorded before pin put/return, so this interval
includes return, retry, fixup, fault dispatch and scheduling; it is not an
isolated fault-body cost. Kernel timestamps use ktime_get_ns; full calls and
verification timestamps use guest CLOCK_MONOTONIC. The advice modes perform
different work. Intentional waits, instrumentation and serial activity affect
these observations; they establish no latency bound or overhead ratio. Row
0's 370.95-µs control advice and other outliers remain without a claimed cause.

Native writers/control independently retain module code, and writers retain
object storage until close. No code was retired. This fixture studies native
translation discard with immutable held pages and no new component, layout
migration, source mutation, entry replay, signal, BPF load or compiler lowering.
It shows that a later original-method entry can be hidden behind the same
copy output, and that observing the end of one callback does not discharge
the ownership of surviving mappings.
