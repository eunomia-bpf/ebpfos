# Native retry rereads changed bytes in a previously touched source prefix

All 64 KVM fixture cases passed and every native bulk copy returned 64
uncopied bytes. In changed-source cases with prefix length p and destination
offset d modulo eight, the final copied prefix was p−d earlier bytes followed
by d changed bytes. The 28 unaligned cases combined both observations of
the source. In the four aligned cases the entire prefix stayed earlier data,
even though the source had changed before wake. The returned prefix count
did not distinguish these outcomes.

## Execution and retained evidence

The one real KVM attempt on 2026-10-10 is
`results/px1-mapping-copy-prefix-mutation-20261010a/`. Its adjacent committed
[measurements.csv](measurements.csv) has 64 rows, 261 columns and 88,286 bytes,
below 1 MB. It contains source-before/after/final observations, three complete
96-byte destinations, remaining counts, alignment, API selection, edge
mapping residency, callback/file ownership, cleanup and timings. The derived
mutation_body_ns column is mutation_end_ns minus mutation_begin_ns. Repeated
run_* columns are one unload summary, not per-row quantities to sum.

Raw retains console.log.gz, build.log.gz, commands.json, summary.txt.gz,
compiler-qemu.txt.gz, derived-ranges.json.gz and copy-assembly.txt.gz,
44,266 bytes together, compressed and untracked. Summary compression was
lossless. The assembly is host disassembly of the existing helper object,
not a guest instruction or register trace. All raw remains retained.

The unchanged small runner builds only the native C module, static C++17
client and a tiny initramfs. It reads the existing
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place, with QEMU
-enable-kvm -cpu host -smp 4 -m 512, serial console, panic=-1 and
kunit.enable=0. Temporary builds were removed. Canonical IR, BTF and images
were not copied. No BPF load or whole-image compile/admission batch ran.

The guest reports Linux 7.1.8-00269-gb809cfaaf37b-dirty, build #63 SMP
PREEMPT_DYNAMIC, dated 2026-10-03, GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1) and GNU ld 2.42. Module/client host compilers
are GCC/g++ 13.3.0; QEMU is 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). Every row records boot_cpu_has(ERMS)=0 and
boot_cpu_has(FSRM)=0. These identities describe the native diagnostic setup;
no product compiler or stock-verifier admission result is claimed.

The console records PX1_CLIENT cases=64 status=pass, module-unload totals
and PX1_EXIT=0, with no WARNING, Oops or kernel BUG. The native copies all
have copy_left=64; ioctl collection success is separate from bulk-copy
success. The native copy API returns a remaining-byte count, not EFAULT.

Two exact serial insertions are joined only in the extractor's parsing view:

- At 1.449963 s, an input-device registration notice splits row 1's
  unmapped_last_close_pgoff key after unmapped_last_close_.
- At 2.435997 s, a clocksource watchdog remote-CPU read-timeout notice splits
  row 9's post_word_6 key after post_w.

No numeric data is synthesized, no row is dropped, and the original notices
and field fragments remain in compressed raw. The guest switches its
clocksource to kvm-clock at 0.774340 s and reports no later switch. Timings
and outliers are retained without attributing their cause. Warning absence
is not a memory-safety or race proof.

## Setup and controlled source change

This follows the previous
[surviving-prefix prototype](../mapping-copy-surviving-prefix/README.md),
using only its middle-page removal. The module creates a three-page native
object in its ring layout. Original byte a=0x20+object_id fills page zero,
except for its header/payload near the page start. The studied source lies
at the page's end. Its later changed byte b=a+0x60 differs from a, zero and
0xee in every case. The object/file methods and type layout stay the same.
Changing the client's task name after creation leaves calls on the original
methods; that name is only a fixture selector, not a kernel view implementation.

Main reserves nine PROT_NONE pages and maps the three source pages into the
middle, read-only and shared. It closes the reader descriptor, checks EBADF
and prefaults/checks page zero. A worker enters COPY_AT, copying p+64 bytes
starting p bytes before the source boundary, with p=8 or 32. Its destination
is an aligned 103-byte kernel buffer plus d=0…7, initially sentinel 0xee.
The module validates bounds, checks access_ok and executes exactly one
copy_from_user or __copy_from_user bulk call. Both run in ordinary task
context and can sleep; neither is an inatomic/nofault copy. The small ioctl
requests are separately copied from the client's resident stack.

The page-one fault captures its original file/object/mm, takes get_file,
drops mmap's read lock, signals entry and sleeps. It never accesses the VMA
after unlock. Main waits for entry and invokes native vm_munmap on page one.
The original mapping splits into two surviving one-page VMAs. mincore over
all three pages fails ENOMEM; individual edge checks report page zero
resident and page two mapped but not resident.

Main records the blocked destination. It reads all p source bytes and checks
a 32-byte guard immediately before them. In changed-source cases it invokes
MUTATE with prefix length p and byte b. That fixture command requires the
controlled copy still asleep and the unmap completed, bounds the update to
1…32 bytes within its own page allocation, and records begin/end times. It
writes the last p bytes through the module's direct kernel address for page
zero. The user VMA remains read-only; no replacement mapping or layout is
installed. This studies a native writer updating the same source storage.

The client then reads the retained user mapping again: all p bytes are b
in changed cases, all a in controls, and the preceding guard is unchanged.
Its second destination snapshot is identical to the first in every case:
the source update itself does not update the already stored destination.
Only then does main arm a 10-ms release timer. The native callback validates
its original file/magic, puts the explicit pin and returns VM_FAULT_RETRY.
Retry finds the missing page one and invokes native exception recovery.
After join, main records the returned count and complete destination; the
source still has the completed update and both edge VMAs still exist. Final
unmap releases those VMAs and the reader, then writer close frees the object.

Unchanged/changed source × eight alignments × two prefixes × two APIs gives
64 cells, one per cell. The unchanged half is the same-run control. The
client checks source updates, blocked snapshots, bounds, lifetimes/order and
a short count, without requiring any final byte formula. The extractor
independently verifies that measured formula from the saved words.

## Prefix contents and earlier stores

The CSV stores mid/post/final destinations as 24 little-endian u32 words
each. Before and after the controlled source update, the blocked destination
contains eight a bytes for p=8, or 32−d a bytes for p=32, followed by sentinel.
All 32 source mutations complete before timer arming; 640 source bytes change
across those cases. Those reads and the unchanged post snapshot distinguish
completed source mutation from later destination effects.

| Destination offset d | Changed cases | Final earlier bytes, p=8 / 32 | Final changed bytes | Uncopied count | Reported progress, p=8 / 32 |
| --- | ---: | --- | ---: | ---: | --- |
| 0 | 4 | 8 / 32 | 0 | 64 | 8 / 32 |
| 1 | 4 | 7 / 31 | 1 | 64 | 8 / 32 |
| 2 | 4 | 6 / 30 | 2 | 64 | 8 / 32 |
| 3 | 4 | 5 / 29 | 3 | 64 | 8 / 32 |
| 4 | 4 | 4 / 28 | 4 | 64 | 8 / 32 |
| 5 | 4 | 3 / 27 | 5 | 64 | 8 / 32 |
| 6 | 4 | 2 / 26 | 6 | 64 | 8 / 32 |
| 7 | 4 | 1 / 25 | 7 | 64 | 8 / 32 |

Every changed final prefix is a repeated p−d times, then b repeated d times.
All 32 unchanged-source controls retain p a bytes instead. After that prefix,
ordinary copy_from_user zeroes the next 64 bytes; __copy_from_user leaves
64 sentinels. Bytes after requested length remain sentinel. Mid/post/final
outside-range guard counts are zero within the instrumented allocation;
this is not proof about arbitrary buffers.

Changed cases retain 528 earlier prefix bytes and 112 changed prefix bytes,
versus 640 earlier prefix bytes in controls. For p=8, all eight earlier bytes
had already been stored before sleep. In fourteen unaligned changed cases
across both APIs, recovery replaces d of them with b: 56 earlier stores are
overwritten. For p=32, the last d destination bytes were still sentinel when
blocked; recovery fills them with b, another 56 changed bytes. No earlier
prefix bytes are zeroed, and no original bytes remain past reported progress.

Aligned changed cases retain their entire earlier prefix despite the source
now being all b. Both aligned and unaligned results differ from a fresh
whole-prefix read of that completed source state. The mixed prefixes also
differ from the uniformly earlier source observation. This run establishes
which stores and bytes survived these controlled phases; it does not trace
every intermediate source state during memset or prove a general snapshot
property for user copies.

The source-supported explanation matches the preceding native controls.
`kernel/arch/x86/include/asm/uaccess_64.h` selects rep_movs_alternative without
FSRM. Its length≥64 non-ERMS path in
`kernel/arch/x86/lib/copy_user_64.S` stores an initial word, aligns the
destination and uses rep movsq. On exception it reconstructs the remaining
count and attempts a byte tail from the faulting word. That tail may start
d bytes before the source page boundary, rereading just those prefix bytes.
With page zero still resident, it reads b from the completed source update
and stops at the page-one hole. With d=0 it starts at the hole and rereads
no earlier bytes. `kernel/include/linux/uaccess.h` supplies ordinary padding
but leaves underscored copies unpadded. Features, byte results and retained
host disassembly support this explanation; no guest register/instruction
trace or universal claim about other CPU paths is made.

## Ownership, timings and limits

Every first unmap leaves two VMAs, three opens and one close. At timer wake
and callback resume the original reader file has three references: the two
VMAs and one explicit callback pin. After return the pin is gone, but one
reader endpoint and two VMAs remain; reader_release_ns is still zero. Final
cleanup closes both edges, balances three opens/closes per object and records
reader release after the last close, with zero VMAs. VMA close and final file
release remain separate events, including deferred fput task work.

Only prefaulted page zero and gated page one invoke callbacks: two per
object. Native byte recovery uses resident page zero; no additional original
callback is recorded. Page two never faults. Gate flags are 2580 and retry
return is 1024. Unload records 64 objects created/freed, 192 pages allocated/
freed, 192 VMA opens/closes, 128 callbacks, 64 reader releases, gates/wakes,
copies/short copies, native unmaps, closes during an outstanding callback,
get_file/fput pairs and retry returns, plus 32 source mutations. Live objects,
wrong layouts and dirty releases are zero. map_stores=0 is the unused payload
store-operation counter; actual prefix writes are counted separately by
prefix_mutations=32.

| Instrumented observation | Unchanged source: min–max | Changed source: min–max |
| --- | --- | --- |
| Native middle-page unmap body | 5.52–57.87 µs | 5.42–16.69 µs |
| Full UNMAP ioctl, including entry wait | 0.076080–0.426300 ms | 0.067310–45.179590 ms |
| Bulk COPY_AT ioctl, including 10-ms hold | 10.127100–10.486130 ms | 10.100580–10.312270 ms |
| Release timer delay | 10.024360–10.057920 ms | 10.021760–10.050880 ms |
| Callback's recorded wait | 10.117690–10.454190 ms | 10.092320–10.279830 ms |
| Final source munmap and reader release | 8.82–43.09 µs | 9.63–92.88 µs |
| Instrumented source-update body | Not invoked | 80–300 ns |
| Full source-update ioctl | Not invoked | 570–860 ns |

Kernel timestamps use ktime_get_ns; full calls use guest CLOCK_MONOTONIC.
The update-body interval includes stores and recording/count operations, so
it is not an isolated memset benchmark. Row 33's 45.179590-ms full unmap
includes waiting for callback entry; its native unmap body is 16.69 µs.
Scheduling, intentional waits, instrumentation and serial output influence
these values. No API overhead comparison or latency bound follows; outliers
were not rerun away.

Native writers and the control descriptor independently keep module code
available. No code was retired. The experiment changes data in one native
object; it tests no new component version, shared-type migration, entry replay,
signal, allocation failure, BPF admission or compiler lowering. Its restart
implication is concrete: replay against the completed changed source would
read b for the whole earlier prefix, while native resumption kept p−d a
bytes and reread only d bytes. Preserving that Linux behavior requires the
restart protocol to account for earlier stores and later source reads;
a returned prefix count alone is insufficient.
