# A successful stale-address unmap does not release a moved mapping

All 32 native KVM cases moved the requested range while retaining its reader
file, original methods and page offsets. Calling munmap on the vacated source
returned success and changed no holder count. Source-remnant removal left the
destination owner alive until its own unmap. This tests a concrete ownership
trap for an effect ledger that remembers only an original virtual address.

The run is
[`results/px1-mapping-move-owners-20261010a/`](../../../../../results/px1-mapping-move-owners-20261010a).
The adjacent [CSV](measurements.csv) contains 32 rows, 117 columns and
11,131 bytes with LF line endings. Twelve repeated `run_*` columns record
the single unload summary; do not sum them. The extractor checks the full
console, case matrix, original fault view, per-page faults, offsets/sizes at
close, holder counts, old-range verdicts, payload checks and final releases.

Three recorded messages interrupt rows. A mouse announcement at 1.433901
seconds splits row 1's `held_last_close_pgo` / `ff=0`. A clocksource watchdog
CPU 3 read timeout at 2.420404 seconds splits row 16's
`only_moved_last_close` / `_pgoff=0`. A stack-depth diagnostic at 3.328973
seconds splits row 31's `offset_page` / `s=2`. The extractor normalizes CRLF
in its parsing view and joins only these three exact fragments. Every value
is present in raw; none is inferred. Compressed raw is unchanged, including
the watchdog diagnostic. Filtered summary lacks continuation-only lines and
is not the extraction source. This repeats the known serial interleaving issue.

The runner built only the native C module and static C++17 client and booted
the existing image in QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`), KVM,
four vCPUs and 512 MiB memory. The guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, `SMP PREEMPT_DYNAMIC`, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. This prototype changes no test-kernel source and executes
no eBPF, verifier admission, socket collection or component replacement.

The module reuses the preceding three-page file fixture. Each native object
has reader and writer files and three separately allocated zeroed pages.
Ring and linear object structs place common data at different offsets.
Ring pages have magic at byte 0, view at byte 4, ordinal at byte 8 and 32
payload bytes at byte 12. Linear pages have payload at byte 0, ordinal at
byte 32, view at byte 36 and magic at byte 40. Task comm selects creation
only. Distinct original mmap and VMA open/close/fault wrappers validate the
original object layout. Fault methods use `vmf->pgoff` to select the page;
close methods record their VMA's page offset and size. Initial mmap records
its open explicitly. No driver-specific VMA mremap callback is installed.

Each case reserves nine anonymous `PROT_NONE` pages. A fixed three-page
read-only `MAP_SHARED` reader mapping replaces only pages 3–5 inside that
application-owned reservation. The destination is reservation page 0 or 6,
so every fixed replacement is inside memory allocated by this client and
cannot overwrite unrelated application mappings. Reader mmap takes
4.970–65.640 µs. Half the cases leave all pages untouched; the other half
validate all original fields and initial bytes in 5.880–12.730 µs and record
three original faults. Initial inspection sees one reader/VMA, one open and
zero closes. The descriptor then closes in 0.510–3.240 µs with an `EBADF`
check. No reader alias or ordinary read remains. Companion writer and control
files retain allocation and native module code but reference no reader file;
the mapping's native code pin is not isolated.

The matrix is two layouts, four move ranges, two page states and two directions:
32 cases. `range=0` moves all three pages; `range=1/2/3` moves only original
page 0/1/2. The task selector remains opposite the original layout. All moves
use equal old/new sizes and `MREMAP_MAYMOVE | MREMAP_FIXED`, without
`MREMAP_DONTUNMAP`. The fixture retains `VM_DONTEXPAND`; no expansion or
resize is attempted. Each move returns exactly the reserved destination.

| Moved range | Cases | VMA holders after move | Opens / closes after move | Move elapsed | Destination final unmap |
|---|---:|---:|---|---|---|
| All three pages | 8 | 1 | 2 / 1 | 6.650–158.320 µs | 24.550–82.480 µs |
| First page | 8 | 2 | 3 / 1 | 8.080–65.420 µs | 27.200–63.570 µs |
| Middle page | 8 | 3 | 4 / 1 | 9.650–82.310 µs | 16.770–42.380 µs |
| Last page | 8 | 2 | 3 / 1 | 7.600–17.760 µs | 8.640–60.760 µs |

Every move records one original source-range close with the requested page
offset and size. Reader presence remains one. Whole relocation replaces one
VMA owner; edge relocation leaves one old fragment plus the destination;
middle relocation leaves two old fragments plus the destination. Reader
presence measures final file release rather than numeric reference count.

`mincore` on the vacated range returns -1 with ENOMEM in every case. This
checks that the subsequent unmap is aimed at an actual hole. `munmap` on
that old range then returns zero in 0.410–1.860 µs without an additional
close callback, holder removal or reader release. A 30.080–32.753 ms hold
preserves the relocated state without page access. This is the trap: syscall
success does not establish that the remembered mapping effect was removed.

The client updates its addresses for moved pages, retaining source addresses
for other pages, then validates all three original layouts, ordinals and
initial payloads. Every untouched case invokes one original fault per page,
including moved pages with nonzero offsets. Every warm case stays at three
faults; no additional fault method is needed after relocation. Cold checks
take 5.060–66.160 µs and warm checks 0.410–39.210 µs, including validation,
clocks and scheduling. These ranges do not isolate fault cost or rank layouts.

A writer ioctl updates all three 32-byte payloads under the object mutex,
taking 0.550–1.910 µs. Validation through the current addresses matches all
3,072 updated bytes and unchanged magic, view and ordinal fields in
0.310–0.360 µs per case. This sequential diagnostic tests neither concurrent
faults/writes nor migration or snapshot consistency.

Unmapping the entire original three-page source range then removes any
remaining source fragments. It takes 0.780–363.160 µs and leaves exactly one
destination VMA and reader. Whole-move cases have no source fragments, so
their source cleanup removes nothing; edge and middle cases close one and
two remaining source VMAs. Each object's closes now equal opens minus one.
A further 30.127–32.161 ms hold retains this destination owner. Its original
fields and updated payload still match in 0.290–1.370 µs, with no further fault.

Final destination unmap takes 8.640–82.480 µs and permits reader release.
Inspection sees zero readers/VMAs, balanced opens/closes, one store and one
fault per original page. Final close offset and size match the moved range;
the reader release snapshot sees zero VMAs and balanced close-counter updates.
The counters update inside native callbacks before their C returns and do
not alone prove frame quiescence. Removing the remaining anonymous reservation
and closing the writer frees every object and page.

The local source explains the transfer.
[`copy_vma_and_data` in `kernel/mm/mremap.c`](../../../../../kernel/mm/mremap.c)
computes the destination page offset from the original VMA plus the moved
range's internal offset, copies the VMA and moves page tables. `move_vma`
then removes the source range for this ordinary move mode.
[`copy_vma` in `kernel/mm/vma.c`](../../../../../kernel/mm/vma.c) copies retained
operations and private data, obtains a file reference and invokes the new
open hook when it creates a destination VMA. Source partial removal can split
remaining ranges. In that same file, `remove_vma` closes each VMA before
putting its file, while `do_vmi_munmap` can return zero for an empty range.
[`mincore` in `kernel/mm/mincore.c`](../../../../../kernel/mm/mincore.c) reports
ENOMEM for an unmapped address range. Ownership follows surviving VMAs and
their files, rather than the address initially returned by mmap.

The unload summary is `created=32 freed=32 live=0 wrong_layout=0
reader_releases=32 dirty_releases=0 mappings_opened=96 mappings_closed=96
map_faults=96 map_stores=32 pages_allocated=96 pages_freed=96`. Opens/closes
are eight whole moves with two each, sixteen edge moves with three each,
and eight middle moves with four each. Faults are 48 prefaults and 48 later
faults in untouched cases. Client/shell report success and module unload
completes. This bounded control covers neither resizing, failed moves,
MREMAP_DONTUNMAP, concurrent mapping changes, fork/exec, memory pressure,
arbitrary device mremap hooks nor actual code retirement.

The CSV retains case 16's 158.320 µs move, case 23's 363.160 µs source cleanup,
case 29's 66.160 µs cold check and case 23's 39.210 µs warm check. No individual
cause or guaranteed bound is claimed. The guest selects `kvm-clock` and reports
normal module taint plus the recorded CPU 3 watchdog read timeout. There is no
client failure, `WARNING`, `Oops` or kernel BUG. Compressed raw contains full
console, successful empty build output, filtered summary, tool versions,
derived ranges and `commands.json`. Raw is retained untracked; temporary builds
were removed. Existing image read in place, with no whole-image batch.
