# Unmapping a remembered source address can leave moved methods alive

The [native KVM prototype](../../experiments/proto/mapping-move-owners/README.md)
closes a reader descriptor, then moves its three-page file mapping or one
selected page. All 32 cases preserve the original reader, methods and page
offsets. Whole, edge-page and middle-page moves leave one, two and three VMA
holders. The vacated range fails mincore with ENOMEM, but munmap on that same
old address returns success without removing any owner or calling another
close hook. Source-remnant cleanup still leaves the destination owner until
its final unmap.

The trap is retaining an inverse that names only the address originally
returned by mmap. After mremap that address can be a hole, and a successful
unmap can remove nothing. An effect ledger must follow the relocated VMA
and any split remnants, their files and original methods. Removing source
addresses or observing a source close callback does not retire the destination.

[`copy_vma_and_data` in `kernel/mm/mremap.c`](../../kernel/mm/mremap.c)
computes the copied range's page offset and moves page tables before source
removal. [`copy_vma` in `kernel/mm/vma.c`](../../kernel/mm/vma.c) copies original
operations/private data and references the retained file; the new open hook
balances later closes. In that source, `do_vmi_munmap` permits success for
an empty range. All untouched controls later fault through original methods
with correct ordinals, including nonzero moved offsets. Warm controls need
no new fault, but still retain the original close callback.

The [analysis](../../experiments/proto/mapping-move-owners/analysis.md) and
[32-row CSV](../../experiments/proto/mapping-move-owners/measurements.csv)
cite retained compressed raw at `results/px1-mapping-move-owners-20261010a/`.
Moves take 6.650–158.320 µs, ineffective stale-source unmaps 0.410–1.860 µs
and final destination unmaps 8.640–82.480 µs. All 3,072 updated bytes and
layout/ordinal fields match; all 32 objects and 96 pages are freed. Three
exact serial-message splits are joined only in the parsing view; raw retains
the device, watchdog and stack-depth diagnostics. These instrumented times
include scheduling/syscalls and are not guaranteed bounds. Control and writer
files independently pin native module code. This is no eBPF replacement or
frame-quiescence proof and tests neither resizing nor MREMAP_DONTUNMAP.
