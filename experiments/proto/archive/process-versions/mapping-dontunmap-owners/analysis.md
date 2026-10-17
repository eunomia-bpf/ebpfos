# Both addresses retain the original file after MREMAP_DONTUNMAP

All 32 native KVM cases left two VMA owners after moving page tables while
preserving the source mapping. Destination access reused warm translations
or faulted untouched pages. Source access invoked the original file fault
methods again, selecting the same original pages. Either unmap order left
one reader and VMA until the last unmap. This answers an effect-ledger
question: moving translations need not remove a source's retained methods.

The run is
[`results/px1-mapping-dontunmap-owners-20261010a/`](../../../../../results/px1-mapping-dontunmap-owners-20261010a).
The adjacent [CSV](measurements.csv) has 32 rows, 105 columns and 9,823 bytes
with LF line endings. Twelve repeated `run_*` columns contain the one module
unload summary; do not sum them. The extractor reads the full compressed
console, checks complete field order, the case matrix, original fault view,
per-page fault counts, VMA opens/closes, payload verdicts and final release.
No console-fragment joins were needed. Every created results directory in
this step is this one run, with this analysis and CSV.

The runner built only a native C module and a static C++17 client. QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) booted the existing image using KVM, four
vCPUs and 512 MiB. The guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, `SMP PREEMPT_DYNAMIC`, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. No test-kernel source was changed. No eBPF program,
verifier admission, component switch or code retirement was executed.

The fixture reuses the preceding three-page native file objects. Each object
owns three separately allocated zeroed pages and reader/writer files. Ring
and linear object structs place common data at different offsets. Ring pages
have magic at byte 0, view at 4, ordinal at 8 and 32 payload bytes at 12;
linear pages have payload at 0, ordinal at 32, view at 36 and magic at 40.
Task comm selects creation only. It changes to the opposite view before
mapping and stays there. Distinct original mmap/open/close/fault wrappers
validate the original object layout. Fault methods use `vmf->pgoff` and return
the object's corresponding page with a reference. There is no driver mremap
hook, page replacement, fault redirection or userfaultfd registration.

The preceding fixture set VM_DONTEXPAND. Local
[`mremap` eligibility](../../../../../kernel/mm/mremap.c) rejects MREMAP_DONTUNMAP
for VM_DONTEXPAND or VM_PFNMAP mappings, and separately disallows resizing.
This new fixture removes VM_DONTEXPAND and retains VM_DONTDUMP, with no
VM_PFNMAP. Only equal-size three-page moves are tested. The rejection is a
source fact, not an executed negative control in this run. No published
prototype or product path was changed to make the experiment possible.

Each case reserves nine anonymous PROT_NONE pages and installs a three-page
read-only MAP_SHARED reader mapping at reservation pages 3–5. The destination
is pages 0–2 or 6–8. Both fixed replacements remain inside application-owned
memory. The matrix is two original layouts × untouched/prefaulted pages ×
below/above destination × destination/source first unmap × two repetitions.
Indices encode those loops in that order. Initial mmap takes 5.040–15.460 µs.
Prefaulted cases validate all three initial pages and record three original
faults; untouched cases have zero faults. All initially have one reader,
one VMA, one open and no close. The reader descriptor closes and F_GETFD
returns EBADF. Writer/control files remain but reference no reader file;
they independently pin native module code and retain allocation ownership.

MREMAP_MAYMOVE | MREMAP_FIXED | MREMAP_DONTUNMAP returns the reserved
destination in every case. Inspection immediately sees two VMA owners,
two opens, zero closes and unchanged fault counters. The source has not
closed. Destination is touched first, then source; every check validates
magic, original view, page ordinal and all 32 initial bytes per page.

| Observation | Cases | Elapsed | Original fault count afterwards |
|---|---:|---|---|
| Move, retaining source | 32 | 3.560–9.770 µs | Unchanged: 0 cold, 3 warm |
| Destination initial check, untouched | 16 | 2.520–8.130 µs | 3 total, one per page |
| Destination initial check, prefaulted | 16 | 0.360–0.490 µs | Still 3, no added faults |
| Source initial check | 32 | 2.080–3.300 µs | 6 total, two per page |
| First unmap | 32 | 2.570–6.420 µs | Still 6; one VMA retained |
| Last unmap | 32 | 7.930–65.590 µs | Still 6; reader released |

The source faults even when it was prefaulted before the move. This is
observed through callback counters, not inferred from a residency query.
For this file, the source fault returns the original backing page; it does
not allocate an anonymous replacement. Warm destination access invokes no
fault callback but still retains the original close method and reader file.

A writer ioctl stores a distinct 32-byte pattern into each original page
under the object mutex in 0.420–0.940 µs. Both source and destination see all
3,072 updated bytes across the run: 6,144 matching byte observations, with
unchanged headers and ordinals. The combined two-address check takes
0.410–0.590 µs per case. Combined with the fixture's same-page fault return,
this establishes the shared backing in this setup. Writes and faults are
sequential; no concurrent-write or snapshot-consistency claim follows.

The first unmap removes three pages at either source or destination. It
records one close at offset zero and size three pages, leaving one VMA,
one reader, two opens and one close. A requested 30 ms hold lasts
30.111–30.308 ms and retains those owners. The remaining address still reads
the updated original fields and bytes in 0.440–1.420 µs without another
fault. The last unmap records a second three-page close and permits final
reader release. Its release snapshot sees zero VMA holders and two closes.
Inspection through the writer sees zero readers/VMAs, balanced opens/closes,
six original faults and one store. Removing the reservation and closing
the writer frees all objects and pages. Counter updates occur inside native
callbacks before their C returns; they alone do not prove frame quiescence.

Local source explains the observed lifetime.
[`copy_vma_and_data` in `kernel/mm/mremap.c`](../../../../../kernel/mm/mremap.c)
copies a VMA with its original page offset and moves page tables. For this
flag, `move_vma` calls `dontunmap_complete` instead of removing the source;
that helper leaves the source VMA mapped.
[`copy_vma` in `kernel/mm/vma.c`](../../../../../kernel/mm/vma.c) copies retained
operations/private data, takes a file reference and invokes the new VMA open
hook. In the same file, `remove_vma` invokes close before dropping its file.
Each surviving address therefore retains the original reader and methods,
even after its translations have moved elsewhere.

The unload summary is `created=32 freed=32 live=0 wrong_layout=0
reader_releases=32 dirty_releases=0 mappings_opened=64 mappings_closed=64
map_faults=192 map_stores=32 pages_allocated=96 pages_freed=96`. Half the cases
prefault 48 pages; destination cold cases fault another 48; every source
refault contributes 96. Client reports 32 cases passed, shell PX1_EXIT=0 and
module unload completes. The CSV retains every timing, including case 1's
65.590 µs last unmap; no causal attribution or guaranteed bound is claimed.
Times include syscalls, validation, clocks and scheduling and do not isolate
single fault cost or rank layouts.

This bounded native experiment covers neither partial DONTUNMAP ranges,
resize/rejection execution, concurrent mapping operations, fork/exec, memory
pressure, userfaultfd behavior, arbitrary driver fault methods nor actual
code replacement. Source refault behavior depends on the mapping's fault
methods; these results are not a rule for every mapping. Raw includes the
normal out-of-tree module taint and stack-depth diagnostics, with no client
failure, WARNING, Oops or kernel BUG. Full console, successful empty build
output, filtered summary, tool versions and derived ranges are compressed;
commands.json records the invocation. Raw remains untracked, temporary tiny
builds were removed, and the canonical image was read in place. No
whole-image batch ran.
