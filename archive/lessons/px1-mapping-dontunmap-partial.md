# Removing a middle range can increase surviving mapping owners

Removing mapped pages does not imply fewer surviving file/method owners. A partial retained-source move and later source unmap can create more live VMAs while preserving original fault offsets and code bindings. [Bounded native evidence](../../experiments/proto/archive/process-versions/mapping-dontunmap-partial/analysis.md).

## What happened

On 2026-10-10 [37754707](https://github.com/eunomia-bpf/ebpfos/commit/377547072b687af261417031430a38e51881a2b8) publishes this four-vCPU/512-MiB KVM control: dirty native Linux 7.1.8 #63, GCC/G++ 13.3.0, GNU ld 2.42, QEMU 8.2.2. Its static C++17 client and native module run no verifier or BPF. [Identities and case matrix](../../experiments/proto/archive/process-versions/mapping-dontunmap-partial/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-dontunmap-partial/README.md)
moves just the middle page of a shared three-page file mapping with
MREMAP_DONTUNMAP, after closing its reader descriptor. All 48 cases retain
the original three-page source VMA and add one destination VMA: two opens,
no closes, two live holders. Faults preserve original page offsets. Warm
destination access needs no new fault; the source middle refaults through
original methods and shares the original page with the destination.

Unmapping the source middle then increases surviving holders from two to
three: the source splits around the removed page, giving two source
fragments plus the destination. Cumulative counts become four opens and
one close. All six removal orders leave the reader alive until the last
holder closes. Each surviving address retains its original fields, updated
bytes and original close method. Source edges and destination can each be
the last owner.

## Root cause

The trap is treating fewer mapped pages as fewer retained owners or treating
a partial move as removal of source ownership. An effect ledger must follow
copied and split VMAs, their retained files and original method bindings.
Original page offset is part of the remaining fault/close behavior. A last
source fragment can retain original code even after the destination is gone.

Local [`kernel/mm/mremap.c`](../../kernel/mm/mremap.c) computes destination
offset from the source VMA plus the moved range's internal offset, moves
page tables and preserves the source for DONTUNMAP.
[`kernel/mm/vma.c`](../../kernel/mm/vma.c) copies operations/private data,
references the file and invokes open for new and split VMAs; close precedes
file release. The experiment permits DONTUNMAP by omitting VM_DONTEXPAND
and tests equal-size moves with no VM_PFNMAP or driver mremap hook.

## Options and trade-offs

Counting removed pages or mmap calls is cheap and misses retained/copied/split owners. Following actual VMA/file references, original offsets and methods preserves the tested Linux behavior at effect-analysis/runtime effort. Forbidding partial moves simplifies tracking but changes supported Linux behavior; globally draining surviving mappings disrupts their users. Migration needs compatible live pages, type epochs and quiescence beyond these counts. No BPF acceptance or replacement performance was measured; source callbacks remain the required effects under [Design P4/P5/P6/Types](../../docs/design.md). [Native source explanation and limits](../../experiments/proto/archive/process-versions/mapping-dontunmap-partial/analysis.md).

The [analysis](../../experiments/proto/archive/process-versions/mapping-dontunmap-partial/analysis.md)
and [48-row CSV](../../experiments/proto/archive/process-versions/mapping-dontunmap-partial/measurements.csv)
cite retained compressed raw at
`results/px1-mapping-dontunmap-partial-20261010a/`. Moves take 4.080–78.490 µs,
source-middle unmaps 3.340–10.150 µs and final unmaps 8.630–79.700 µs. All
48 objects and 144 pages are freed; 192 opens/closes balance, per-page faults
are 1/2/1 and all 6,144 updated-byte observations match. Two exact console
splits are joined only for parsing; raw retains the watchdog and unload
messages. Timings include scheduling and validation and establish no bound.
Writer/control files independently pin native code; no eBPF replacement,
concurrent mapping changes or frame quiescence was tested. LS owns the index.

## Decision and rule location

[Design Safety and object-selected views](../../docs/design.md) owns preservation of original holders/methods until actual release; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest native-only evidence. The prototype establishes this owner-count counterexample, not an implemented ledger or source-independent retirement test. Twelve repeated unload-summary CSV fields represent one run and must not be summed. [Analysis/CSV](../../experiments/proto/archive/process-versions/mapping-dontunmap-partial/analysis.md).

## Notice it early

Inspect the owner graph after copy, page-table transfer, each split and each close; check surviving offsets/methods and the last release in every removal order. Separate callback counters from full return quiescence. These are the recorded matrix's observations, not a compiled switching test. [Six removal orders and original fault controls](../../experiments/proto/archive/process-versions/mapping-dontunmap-partial/analysis.md).

## Related lessons

[Whole retained-source move](px1-mapping-dontunmap-owners.md), [mapping splits](px1-mapping-split-owners.md), [mapping moves](px1-mapping-move-owners.md), [failed destination rollback](px1-mapping-move-rollback.md).
