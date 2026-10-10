# Removing a middle range can increase surviving mapping owners

The [native KVM prototype](../../experiments/proto/mapping-dontunmap-partial/README.md)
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

The [analysis](../../experiments/proto/mapping-dontunmap-partial/analysis.md)
and [48-row CSV](../../experiments/proto/mapping-dontunmap-partial/measurements.csv)
cite retained compressed raw at
`results/px1-mapping-dontunmap-partial-20261010a/`. Moves take 4.080–78.490 µs,
source-middle unmaps 3.340–10.150 µs and final unmaps 8.630–79.700 µs. All
48 objects and 144 pages are freed; 192 opens/closes balance, per-page faults
are 1/2/1 and all 6,144 updated-byte observations match. Two exact console
splits are joined only for parsing; raw retains the watchdog and unload
messages. Timings include scheduling and validation and establish no bound.
Writer/control files independently pin native code; no eBPF replacement,
concurrent mapping changes or frame quiescence was tested. LS owns the index.
