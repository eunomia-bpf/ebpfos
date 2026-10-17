# A failed move restores source ownership but removes the previous destination

All 32 native KVM cases returned EIO from the original driver mremap method.
Linux restored source ownership and page contents, including warm source
translations. It removed the temporary destination VMA. In all 16 cases
with another reader mapped at the fixed destination, that earlier mapping
was removed and its reader released. The destination remained a hole after
the error. This distinguishes the source rollback path from a transaction
that restores every affected owner.

The run is
[`results/px1-mapping-move-rollback-20261010a/`](../../../../../results/px1-mapping-move-rollback-20261010a).
The adjacent [CSV](measurements.csv) has 32 rows, 121 columns and 11,220 bytes
with LF endings. Fourteen repeated `run_*` columns contain the single unload
summary; do not sum them. Extraction reads the full compressed console and
checks field order, the complete case matrix, original remap method/offset/
size, error and hole verdicts, reader/VMA counts, closes, faults, payloads
and release snapshots. No serial-fragment repairs were needed. This step
created only this results directory, cited here with its key data.

Only the native C module and static C++17 client were built. QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`) booted the existing image with KVM, four
vCPUs and 512 MiB. The guest reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, SMP PREEMPT_DYNAMIC, built October 3
with GCC `Ubuntu 13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. Host GCC/G++ are
13.3.0 and ld is 2.42. No test-kernel source was changed. No eBPF, verifier
admission, migration, component switch or code retirement ran.

The module reuses the three-page native file fixture and adds a deliberately
failing original VMA mremap method. Each object has reader/writer files and
three separately allocated zeroed pages. Ring and linear structs place
common data at different offsets. Ring pages have magic at byte 0, original
view at 4, ordinal at 8 and 32 payload bytes at 12. Linear pages have payload
at 0, ordinal at 32, view at 36 and magic at 40. Creation follows task comm;
original mmap/open/close/fault/remap wrappers validate each object's original
layout. Fault returns the object's original page selected by `vmf->pgoff`.
Close records its VMA offset and size. Initial mmap explicitly records open.
Both layouts' remap methods record the destination VMA's original view,
page offset, size and call count, then return -EIO without any other effect.
The original fault, close and remap methods are retained from file creation.

Every case creates a source object of layout 1 or 2 and a companion object
of the opposite layout. The latter is called the victim in source/CSV
because its mapping may be displaced. Creating it even in unused-destination
controls makes cleanup identical. Task view remains opposite the source
layout for the measured operation. Writer/control files independently retain
allocation and native module code but reference neither reader file. This
is no isolated measurement of a VMA's native code pin.

The client reserves nine PROT_NONE anonymous pages and maps source read-only,
MAP_SHARED, at reservation pages 3–5. Destination is reservation pages 0–2
or 6–8. Occupied cases install the companion's three-page reader mapping
there; unused cases retain the anonymous reservation. All fixed replacements
remain inside application-owned memory. Source mmap takes 3.780–65.590 µs.
Half the cases validate all source pages before moving, and also all companion
pages when mapped; these prefaults record three faults per mapped object.
Other cases leave pages untouched. Both reader descriptors close in a
combined 0.600–6.740 µs, with F_GETFD returning EBADF for each afterwards.

Source initially has one reader/VMA, one open, no close and no remap call.
An occupied companion has the same holder counts; an unmapped companion's
reader has already released with zero opens/closes. Companion writers stay
open in either case so their reader-release state remains inspectable.

The matrix is two source layouts × two page states × two destination states
× two directions × ordinary/DONTUNMAP move, in that loop order: 32 cases.
Each move requests three pages to three pages with MREMAP_MAYMOVE |
MREMAP_FIXED, adding MREMAP_DONTUNMAP in half the cases. The fixture has
VM_DONTDUMP without VM_DONTEXPAND or VM_PFNMAP, so DONTUNMAP is eligible.
Every case executes exactly one original remap callback; it sees original
view, offset zero and three-page destination size and returns -EIO. The
syscall returns MAP_FAILED with errno EIO in all cases.

| Fixed destination | Move mode | Cases | Failed move elapsed | Companion reader afterwards |
|---|---|---:|---|---|
| Unused reservation | Ordinary | 8 | 4.480–17.000 µs | Already released before move |
| Unused reservation | DONTUNMAP | 8 | 5.280–8.610 µs | Already released before move |
| Other reader mapping | Ordinary | 8 | 4.990–20.720 µs | Released by destination removal |
| Other reader mapping | DONTUNMAP | 8 | 6.230–12.000 µs | Released by destination removal |

Immediately after failure, every source has one VMA and one reader, two
cumulative opens and one close. The extra open and close belong to its
temporary destination; close records offset zero and size three pages.
Original source faults remain at zero for untouched cases or three for
prefaulted cases. The previous destination reader has zero VMAs/readers:
occupied cases have one open and one close, with release observing zero
holders and one close. No companion remap callback runs. The untouched
companion's faults stay zero; warm companion's faults stay three. It has
not been restored under a new VMA, and its writer still retains allocation.

mincore on the requested destination returns -1 with ENOMEM in all 32 cases.
This establishes a hole after failure even where a file mapping previously
existed. The client does not dereference that hole. It validates all source
magic, original views, ordinals and initial payload bytes. Cold checks take
2.580–39.400 µs and invoke exactly one original fault per source page. Warm
checks take 0.370–0.460 µs and invoke no new fault, establishing that the
rolled-back source translations work without refaulting. All cases now have
three source faults total, one per page. These counter observations are
actual fault calls; no residency query is used to infer translation reuse.

A writer ioctl updates all three original source payloads under their mutex
in 0.440–11.280 µs. Source reads match every one of 3,072 changed payload
bytes and unchanged headers/ordinals, taking 0.290–0.480 µs per case. A
requested 30 ms hold lasts 30.075–34.990 ms. Inspection afterwards retains
one source reader/VMA, two opens/one close, three faults and one store;
companion reader release remains unchanged. Writes/faults are sequential;
no concurrent snapshot, migration or write-rollback claim follows.

Final source unmap takes 8.440–116.370 µs and releases its reader with zero
VMA holders and balanced two opens/closes. Inspection still sees the one
failed original remap call and the original view/size/offset. Removing the
anonymous reservation and closing both writers frees all 64 objects and
192 pages. Counter updates occur inside native callbacks before their C
returns and alone do not prove frame quiescence.

The local source explains the differing rollback scope.
[`mremap_to` in `kernel/mm/mremap.c`](../../../../../kernel/mm/mremap.c) first unmaps
the requested fixed destination. Later `copy_vma_and_data` creates the new
source-derived VMA and moves source page tables into it before invoking the
driver remap callback. On its error, Linux moves those entries back to the
original source, changes the cleanup range to the new VMA and removes that
VMA. The error path does not recreate the previous destination mapping.
The DONTUNMAP completion helper runs only on success, so failure uses the
same source restoration and temporary-destination removal in both modes.
[`copy_vma` and `remove_vma` in `kernel/mm/vma.c`](../../../../../kernel/mm/vma.c)
copy retained original methods/private data, take a file reference and invoke
open for the temporary destination, then close before dropping its file.
The observed file/VMA counts follow that sequence. This is an observed
Linux syscall behavior, not a claim that Linux promises complete rollback.

The unload summary is `created=64 freed=64 live=0 wrong_layout=0
reader_releases=64 dirty_releases=0 mappings_opened=80 mappings_closed=80
map_faults=120 map_stores=32 pages_allocated=192 pages_freed=192
remap_calls=32 remap_failures=32`. Opens/closes are 64 source callbacks and
16 occupied companion mappings. Faults are 48 source prefaults, 48 cold
source faults and 24 warm companion prefaults. All 32 client cases passed,
PX1_EXIT=0 and module unload completed. The CSV retains case 7's 39.400 µs
cold validation, case 18's 34.990 ms hold, case 31's 11.280 µs store and
case 27's 116.370 µs final unmap. Times include syscalls, validation, clocks
and scheduling; no individual cause, isolated fault cost, layout ranking
or guaranteed bound is claimed.

This bounded native diagnostic covers neither partial ranges, earlier
validation failures, driver callbacks with their own side effects, concurrent
mapping operations, allocation-failure injection, fork/exec, memory pressure,
userfaultfd nor real replacement transactions. The guest records normal
module taint, stack-depth diagnostics and a CPU 3 watchdog read timeout at
3.114123 seconds. There is no client failure, WARNING, Oops or kernel BUG.
Full console, successful empty build output, filtered summary, tool versions
and derived ranges are compressed; commands.json records invocation. Raw
remains untracked and retained. Tiny temporary builds were removed, existing
image read in place, and no whole-image batch ran.
