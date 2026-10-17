# A partial retained-source move followed by unmap increases live holders

All 48 native KVM cases copied the middle-page mapping into a new VMA while
retaining the original source VMA. Original page offsets survived both the
move and source refault. Unmapping the source middle then left three live
holders: two original source fragments and the destination. Every removal
order retained the reader until the last holder closed. This answers a
concrete effect-ledger question about partial moves and removal: removing
part of a mapping can increase the number of surviving VMA owners.

The run is
[`results/px1-mapping-dontunmap-partial-20261010a/`](../../../../../results/px1-mapping-dontunmap-partial-20261010a).
The adjacent [CSV](measurements.csv) contains 48 rows, 129 columns and 17,193
bytes with LF endings. Twelve repeated `run_*` columns contain the one unload
summary; do not sum them. The extractor checks complete field order, case
matrix, original fault view, VMA holder/open/close counts, final fault counts,
close offsets/sizes, payload verdicts and reader-release snapshots. This
step created only this results directory; its analysis and key data are here.

Two messages interrupt rows in the full serial console. At 3.105918 seconds,
a clocksource watchdog CPU 3 read timeout splits row 9's `spl` /
`it_last_close_pgoff=1`. At 5.518128 seconds, the module's entire PX1_RESULT
unload summary splits row 46's `sourc` / `e_updated_bad=0`. The extractor reads
the actual unload summary first, then joins only these two exact recorded
fragments in its parsing view. Every field and value is present in raw;
none is inferred. The compressed console is unchanged, including the
watchdog diagnostic. The filtered summary lacks continuation-only lines
and is not the CSV extraction source. Console interleaving also means the
unload line's displayed position is not client execution order.

The runner built only a native C module and static C++17 client. QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) used KVM, four vCPUs and 512 MiB to boot
the existing image. The guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, SMP PREEMPT_DYNAMIC, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. No test-kernel source was changed. No eBPF program,
verifier admission, component switch, migration or code retirement ran.

The module reuses the preceding three-page native file fixture. An object
has reader/writer files and three separately allocated zeroed pages. Ring
and linear objects place common data at different offsets. Ring pages store
magic at byte 0, original view at 4, page ordinal at 8 and 32 payload bytes
at 12. Linear pages store payload at 0, ordinal at 32, view at 36 and magic
at 40. Creation uses task comm; the client then changes to the opposite view
for all later operations. Original layout-specific mmap/open/close/fault
wrappers validate the original object. Fault methods select the original
page using `vmf->pgoff`; close records page offset and VMA size. Initial
mmap explicitly records its open. There is no driver-specific mremap hook.
The mapping retains VM_DONTDUMP, has no VM_DONTEXPAND or VM_PFNMAP, and only
equal-size moves are attempted. This is an allowed-file control rather
than a test of flag rejection, resizing or arbitrary device methods.

Each case reserves nine anonymous PROT_NONE pages, installs the three-page
read-only MAP_SHARED reader at reservation pages 3–5 and chooses reservation
page 0 or 6 as the one-page destination. All fixed replacements stay inside
application-owned memory. Initial mmap takes 3.500–36.130 µs. Half the cases
validate all source pages before moving, producing three original faults;
the other half leave pages untouched. The initial state has one reader/VMA,
one open and no close. Reader descriptor close takes 0.400–7.500 µs and
F_GETFD returns EBADF afterwards. Writer and control files remain, but hold
no reader-file reference. They independently retain native module code
and allocation; this experiment does not isolate a mapping's native code pin.

The matrix is two layouts × two page states × two directions × six unmap
orders, in that loop order. Each case moves source page 1 with
MREMAP_MAYMOVE | MREMAP_FIXED | MREMAP_DONTUNMAP, old and new lengths one
page. Every call returns the reserved destination. Immediately afterwards,
inspection sees exactly two VMA holders, two opens and no close. The move
adds a one-page destination and leaves the three-page source as one owner.
Fault counters are unchanged at this point.

| Stage | VMA holders | Opens / closes | Original faults | Elapsed |
|---|---:|---|---|---|
| Middle-page move | 2 | 2 / 0 | 0 cold or 3 warm | 4.080–78.490 µs |
| Destination check, cold | 2 | 2 / 0 | 1, original page 1 | 1.890–7.990 µs |
| Destination check, warm | 2 | 2 / 0 | Still 3 | 0.220–0.350 µs |
| All source pages checked | 2 | 2 / 0 | 4 total, per page 1/2/1 | 1.310–11.470 µs |
| Source middle unmap | 3 | 4 / 1 | Still 4 | 3.340–10.150 µs |
| First surviving range unmap | 2 | 4 / 2 | Still 4 | 1.890–43.380 µs |
| Second surviving range unmap | 1 | 4 / 3 | Still 4 | 1.880–4.040 µs |
| Last surviving range unmap | 0 | 4 / 4 | Still 4, reader released | 8.630–79.700 µs |

Destination is touched first. Cold cases fault only original page 1 there;
warm cases reuse its moved translation. All source pages are then checked.
Cold cases fault each source page; warm cases refault only the source middle.
Both reach four original faults: one each for pages 0 and 2, two for page 1.
All magic, original views, ordinals and initial payloads match. The source
check takes 2.240–11.470 µs cold or 1.310–2.020 µs warm. Counter observations
establish actual callbacks; no residency query is used to infer them.

A writer ioctl changes all three original 32-byte payloads under a mutex in
0.430–1.010 µs. A combined check through all source pages and the destination
matches 4,608 distinct updated bytes and 6,144 byte observations across the
run, with unchanged headers. It takes 0.350–0.570 µs per case. The fixture's
fault methods return the same original page for page offset 1, so source and
destination share that page. No concurrent faults/writes or snapshot
consistency were tested.

The source's middle-page unmap records one close at offset 1, size one page.
Two splitting opens and that close change live holders from two to three,
with four cumulative opens and one close. The surviving ranges are source
page 0, destination page 1 and source page 2. CSV owner numbers 0/1/2 are
also their original offsets; owner 1 denotes the destination. Orders are
(0,1,2), (0,2,1), (1,0,2), (1,2,0), (2,0,1), (2,1,0). Every order runs under
both layouts, both page states and both directions.

Each of the first two surviving-range unmaps records exactly one close
with the removed range's offset and one-page size. Two holders then one
remain, without reader release. The two remaining pages are checked after
the first removal in 0.250–0.400 µs. After the second removal, a requested
30 ms hold lasts 30.087–30.618 ms, preserving the single holder. Its original
fields and updated bytes match in 0.290–1.320 µs without added faults. Each
source edge and the destination is last in 16 cases. The last unmap balances
four opens/closes, leaves zero VMA holders and releases the reader. Release
records zero holders and four closes. Writer inspection still reports the
original view, four faults and one store. Closing the writer after anonymous
reservation cleanup frees every object and page. These counter updates
happen inside native callbacks before they return; they do not prove frame
quiescence.

Local [`kernel/mm/mremap.c`](../../../../../kernel/mm/mremap.c) explains the partial
transfer: `copy_vma_and_data` adds the source-range internal page offset to
the original VMA offset, copies a destination VMA and moves page tables.
`dontunmap_complete` keeps the source instead of calling source unmap.
[`kernel/mm/vma.c`](../../../../../kernel/mm/vma.c) copies original operations and
private data, takes a file reference and calls the new VMA's open hook.
Partial unmap splits the source around the removed page; splitting copies
VMA state and invokes opens, while removal closes before dropping its file.
These separate owners preserve the original offsets and methods. A ledger
cannot derive surviving ownership from only the number of removed pages.

The unload summary is `created=48 freed=48 live=0 wrong_layout=0
reader_releases=48 dirty_releases=0 mappings_opened=192 mappings_closed=192
map_faults=192 map_stores=48 pages_allocated=144 pages_freed=144`. Prefaults
contribute 72 faults, cold destination checks 24, cold source checks 72 and
warm source-middle checks 24. All 48 client cases pass, PX1_EXIT=0 and module
unload completes. Raw retains case 14's 78.490 µs move, case 16's 152.270 µs
prefault and case 27's 43.380 µs first removal. No individual cause or
guaranteed bound is claimed; times include clocks, syscalls, validation
and scheduling rather than isolated fault costs or layout rankings.

This bounded native run excludes failed moves, fixed destinations backed
by another reader, resize, concurrent mapping changes, fork/exec, memory
pressure, userfaultfd, arbitrary driver methods and actual replacement.
The guest includes normal module taint, stack-depth diagnostics and the
recorded watchdog read timeout, with no client failure, WARNING, Oops or
kernel BUG. Full console, successful empty build output, filtered summary,
compiler/QEMU identities and derived ranges are compressed; commands.json
records invocation. Raw remains untracked and is retained. Tiny temporary
builds were removed, the existing image was read in place, and no
whole-image batch ran.
