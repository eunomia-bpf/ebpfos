# Moving translations can leave two owners of original file methods

The [native KVM prototype](../../experiments/proto/mapping-dontunmap-owners/README.md)
closes a reader descriptor and moves its whole three-page file mapping with
MREMAP_DONTUNMAP. All 32 cases retain the original source VMA and add a
destination VMA: two opens, no close, one reader file still alive. Warm
translations move to the destination without added faults there. Touching
the source invokes original fault methods again for each page. Those methods
return the same original pages; both addresses see the writer's update.
Either unmap order leaves one reader and original VMA owner until the last
unmap. Address retention includes the ability to call original code again.

The trap is treating a move of page tables as removal of the source effect,
or treating an address without its former translations as harmless. The
effect ledger must retain both source and destination VMAs, their files and
original open/close/fault methods. Removal of either one alone cannot retire
those methods. Source fault behavior depends on the file's methods; this
fixture's shared original pages do not predict anonymous or userfaultfd
mapping behavior.

Local [`kernel/mm/mremap.c`](../../kernel/mm/mremap.c) rejects this flag on
VM_DONTEXPAND or VM_PFNMAP mappings and rejects resizing. The fixture removes
VM_DONTEXPAND only in this new prototype and tests equal-size moves. This
eligibility restriction is a source fact; no negative control was run here.
`copy_vma_and_data` moves page tables and `dontunmap_complete` preserves the
source VMA. [`copy_vma` in `kernel/mm/vma.c`](../../kernel/mm/vma.c) copies
original operations/private data, takes a file reference and invokes the
new open hook. VMA close precedes its file release.

The [analysis](../../experiments/proto/mapping-dontunmap-owners/analysis.md)
and [32-row CSV](../../experiments/proto/mapping-dontunmap-owners/measurements.csv)
cite retained compressed raw at
`results/px1-mapping-dontunmap-owners-20261010a/`. Moves take 3.560–9.770 µs;
source refault checks 2.080–3.300 µs; last unmaps 7.930–65.590 µs. All 32
objects and 96 pages are freed, 64 VMA opens/closes balance, and all 6,144
updated byte observations across both addresses match. These instrumented
elapsed times include scheduling and validation and establish no guaranteed
bound. Companion writer/control files independently pin native module code.
No eBPF replacement or native-frame quiescence was tested. LS owns the
lessons index.
