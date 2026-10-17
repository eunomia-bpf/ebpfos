# Split mappings retain separate owners after permission restoration

All 48 native KVM cases retained three VMA holders after restoring the middle
page's original read permission. Each subsequent unmap closed exactly its
own original mapping operation. The reader file released only after the last
part disappeared. This directly tests split/partial-removal ownership rather
than a compiler implementation or component replacement.

The run is
[`results/px1-mapping-split-owners-20261010a/`](../../../../../results/px1-mapping-split-owners-20261010a).
The adjacent [CSV](measurements.csv) contains 48 rows, 124 columns and
16,916 bytes with LF line endings. Twelve repeated `run_*` columns record
the single unload summary; do not sum them. The extractor checks the complete
console, case matrix, holder/open/close counts, per-page faults, original fault
view, payload verdicts and reader-release snapshots.

Two serial-console device messages interrupt row 1. The mouse announcement at
2.463906 seconds splits `single_held_sto` / `res=1`; the keyboard announcement
at 2.539976 seconds splits `third` / `_page_faults=1`. Initial extraction
refused the incomplete row. The extractor normalizes CRLF in its parsing view
and joins only these two exact recorded fragments; both field names and their
values are present in raw. No missing value is inferred. The compressed raw
console is unchanged. The filtered summary omits continuation-only lines and
is not the extraction source. This is the previously observed serial-output
interleaving issue, rather than a new execution failure.

The runner built only this native C module and static C++17 client. QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) booted the existing image using KVM, four
vCPUs and 512 MiB memory. The guest identifies Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, `SMP PREEMPT_DYNAMIC`, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. This prototype changes no test-kernel source and executes
no eBPF, verifier admission, socket collection or component switching.

The smallest setup for this question is one native object with a reader file,
companion writer and three separately allocated zeroed pages. Unlike the
preceding prototype, it requires neither a socket cycle nor fork/exec. Task
comm selects creation only. Ring and linear native object structs place their
common data at different offsets. Ring pages contain magic at byte 0, view
at byte 4, page ordinal at byte 8 and 32 payload bytes at byte 12. Linear
pages contain payload at byte 0, ordinal at byte 32, view at byte 36 and magic
at byte 40. Distinct original mmap, VMA open, close and fault wrappers validate
the original object layout. Fault methods use `vmf->pgoff` to return the proper
page with a page reference; close methods record their VMA's page offset and
size. Initial mmap explicitly records its open hook.

The matrix is two layouts, six permutations of page unmap order, two initial
page states and two repeats: 48 objects and 144 pages. The application selects
the opposite task creation view before mapping and keeps it through all later
operations. It creates a 12,288-byte read-only `MAP_SHARED` mapping, taking
5.490–35.770 µs. Twenty-four cases leave all pages untouched; the other 24
validate magic, view, ordinal and initial payload on all three pages in
5.020–12.720 µs, invoking three original faults. Initial inspection records
one reader and VMA, one open, no closes and zero or three faults.

The reader descriptor then closes in 0.370–2.770 µs with an `EBADF` check.
There is no duplicate reader descriptor or entered ordinary read. The writer
retains object allocation and can inspect it, but references no reader file.
Reader presence records final reader-file release rather than its numeric
reference count. Control and writer descriptors also pin native module code,
so this does not isolate the mapping's native code pin.

`mprotect` changes only the middle page to `PROT_NONE`, taking
3.550–16.140 µs. No protected-page access is attempted. Inspection sees three
VMA holders and three opens with zero closes, and unchanged fault count.
Restoring the middle page to `PROT_READ` takes 0.680–1.140 µs and leaves these
counts unchanged. Restored permissions do not imply restored VMA structure.

| Original layout | Prefault all pages | Cases | Split | Restore permissions | Validate two surviving pages | Final unmap |
|---|---|---:|---|---|---|---|
| Ring | No | 12 | 3.550–12.680 µs | 0.680–0.780 µs | 7.260–17.550 µs | 20.170–97.510 µs |
| Ring | Yes | 12 | 7.350–16.140 µs | 0.890–1.000 µs | 0.530–1.390 µs | 30.590–59.710 µs |
| Linear | No | 12 | 6.150–11.250 µs | 0.690–0.750 µs | 7.850–20.970 µs | 11.710–110.040 µs |
| Linear | Yes | 12 | 5.380–13.470 µs | 0.870–1.140 µs | 0.370–1.840 µs | 12.130–113.160 µs |

The first selected one-page unmap takes 1.550–1,158.000 µs, leaving the reader
alive with two VMA holders, three opens and one close. The close snapshot's
page offset equals the selected page ordinal and its size is one page, across
every permutation. A 30.100–35.412 ms hold preserves this state without touching
the surviving pages. Then volatile loads validate both survivors' original
fields and initial payloads. All untouched cases invoke exactly two original
faults with correct offsets: the removed page never faults and each survivor
faults once. Prefaulted cases remain at three faults with no additional callback.
Fault view always equals the original object layout. These check timings include
faults, validation loops and clocks, rather than isolated handler costs.

A writer ioctl copies three 32-byte tagged payloads into the object's pages
under its mutex, taking 0.530–2.830 µs. The first unmapped page still belongs to
the allocation, but its application mapping is gone and its update is not read
back. The two surviving pages' distinct updated payloads, ordinals, magic and
view all match in 0.270–0.360 µs. There are 3,072 distinct surviving payload
bytes validated across the 48 cases. This is a sequential page update; there
is no concurrent snapshot or migration protocol.

The second selected unmap takes 6.310–141.000 µs, leaving one reader and VMA,
three opens and two closes. Its close offset also matches the selected ordinal
with size one page. A further 30.102–38.956 ms hold preserves the last holder.
That last page again matches its original fields and updated payload, taking
0.280–1.330 µs, without another fault. Final unmap takes 11.710–113.160 µs,
records the third original close callback and permits reader release. Inspection
finds reader and VMA counts zero, three balanced opens/closes, one store and
unchanged per-page fault counts. The reader release snapshot sees zero VMAs
and three completed close-counter updates. Those counters update inside native
callbacks before their C returns; they alone do not prove frame quiescence.
Writer close frees each object's three pages and allocation.

The local source explains the lasting split.
[`mprotect_fixup` in `kernel/mm/mprotect.c`](../../../../../kernel/mm/mprotect.c)
calls `vma_modify_flags` to adjust the selected range.
[`vma_modify` / `__split_vma` in `kernel/mm/vma.c`](../../../../../kernel/mm/vma.c)
split both boundaries, duplicate the VMA, obtain another file reference, adjust
page offsets and invoke the copied open hook. The same file can therefore
have several VMA owners without another mmap or descriptor installation.
`can_merge_remove_vma` allows removing a VMA during merging only when it has
no close hook. Every VMA here retains its original close hook, so the attempted
permission restoration does not merge them. `remove_vma` calls that hook before
putting its file. A single partial unmap consequently cannot retire all methods.

The unload summary is `created=48 freed=48 live=0 wrong_layout=0
reader_releases=48 dirty_releases=0 mappings_opened=144 mappings_closed=144
map_faults=120 map_stores=48 pages_allocated=144 pages_freed=144`. Opens are
48 initial mappings plus 96 split copies; each final set has three closes.
Faults are 72 prefaulted-page accesses and 48 later faults on untouched surviving
pages. Client and shell report success and unload completes.

Case 25's 1,158.000 µs first unmap, case 13's 141.000 µs second unmap and case
39's 38.956 ms final-page hold remain in the CSV. Instrumented elapsed times
include scheduling and syscall overhead; no individual cause, layout performance
ranking or guaranteed bound is claimed. This bounded control covers neither
VMAs without close hooks, split failure, writable/private mappings, concurrent
faults, fork, exec, mremap, memory pressure nor actual code retirement.

The guest selects `kvm-clock` and reports normal module taint, with no client
failure, `WARNING`, `Oops`, kernel BUG or watchdog read timeout. Compressed raw
contains full console, successful empty build output, filtered summary, tool
versions, derived ranges and `commands.json`. It remains retained and untracked;
temporary builds were removed. The existing image was read in place and no
whole-image batch ran.
