# Moving translations can leave two owners of original file methods

Moving page tables does not necessarily remove the source VMA or its future callbacks. With MREMAP_DONTUNMAP, an address that lost its translations can fault through the original methods again; retirement must account for both surviving owners. [Observed source refaults and lifetime](../../experiments/proto/archive/process-versions/mapping-dontunmap-owners/analysis.md).

## What happened

On 2026-10-10 [ac7a8c2a](https://github.com/eunomia-bpf/ebpfos/commit/ac7a8c2ad5c88c00cdd84c38d5512338f60bfe9f) publishes 32 native C-module/static C++17-client cases. Dirty native Linux `7.1.8 #63`, four-vCPU/512-MiB KVM, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2 are identified in the [analysis](../../experiments/proto/archive/process-versions/mapping-dontunmap-owners/analysis.md). No BPF or component switch runs.

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-dontunmap-owners/README.md)
closes a reader descriptor and moves its whole three-page file mapping with
MREMAP_DONTUNMAP. All 32 cases retain the original source VMA and add a
destination VMA: two opens, no close, one reader file still alive. Warm
translations move to the destination without added faults there. Touching
the source invokes original fault methods again for each page. Those methods
return the same original pages; both addresses see the writer's update.
Either unmap order leaves one reader and original VMA owner until the last
unmap. Address retention includes the ability to call original code again.

## Root cause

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

## Options and trade-offs

Treating moved translations as transferred ownership is inexpensive and misses the source's later fault/close code. Recording both actual VMA/file owners preserves Linux behavior at effect-analysis and lifetime-bookkeeping effort. Restricting supported mapping modes would change the Linux interface. Rebinding both mappings to a new implementation needs compatible pages, source/destination fault behavior, type epochs and quiescence; the same-page native fixture establishes none of those replacement conditions. Warm-page reuse may avoid a fault but still needs original close methods. Stock checks and runtime performance of compiled mapping code remain unmeasured. [Design Safety/P4/P5](../../docs/design.md), [bounded fixture](../../experiments/proto/archive/process-versions/mapping-dontunmap-owners/analysis.md).

## Decision and rule location

[Design Safety and object-selected views](../../docs/design.md) owns retirement following all surviving owners. The prototype's equal-size eligible mappings expose that obligation; source restrictions are not negative tests, and no broader mapping or reclamation theorem follows. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns faithful source and execution scope.

## Notice it early

Inspect source and destination owners independently after moving translations; touch both cold and warm cases, then try both unmap orders. Preserve original page offsets/layout and check the final release only after the last owner disappears. The [32-row CSV](../../experiments/proto/archive/process-versions/mapping-dontunmap-owners/measurements.csv) distinguishes 3,072 updated bytes from 6,144 observations through two addresses and keeps repeated unload-summary fields separate from case totals.

The [analysis](../../experiments/proto/archive/process-versions/mapping-dontunmap-owners/analysis.md)
and [32-row CSV](../../experiments/proto/archive/process-versions/mapping-dontunmap-owners/measurements.csv)
cite retained compressed raw at
`results/px1-mapping-dontunmap-owners-20261010a/`. Moves take 3.560–9.770 µs;
source refault checks 2.080–3.300 µs; last unmaps 7.930–65.590 µs. All 32
objects and 96 pages are freed, 64 VMA opens/closes balance, and all 6,144
updated byte observations across both addresses match. These instrumented
elapsed times include scheduling and validation and establish no guaranteed
bound. Companion writer/control files independently pin native module code.
No eBPF replacement or native-frame quiescence was tested. LS owns the
lessons index.

## Related lessons

[Ordinary mapping relocation](px1-mapping-move-owners.md), [mapping splits](px1-mapping-split-owners.md), [inherited VMA ownership](scm-rights-lifetimes.md#px1-scm-rights-cycle-inherited-mapping), [translation versus PTE bytes](pte-fence-versus-tlb-invalidation.md).
