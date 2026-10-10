# Reversing a permission change need not undo a mapping split

The [native KVM prototype](../../experiments/proto/mapping-split-owners/README.md)
maps one reader's three pages and closes its descriptor. Changing the middle
page to `PROT_NONE` adds two VMA holders; restoring `PROT_READ` leaves all
three. Every tested unmap order reduces holders through two, one and zero.
Original fault and close methods remain valid on surviving portions; only
the last unmap permits reader-file release. All 48 cases pass, with all 144
mapping opens/closes balanced and all 144 pages freed.

The trap is counting mapping effects by original mmap calls or treating
permission restoration as the inverse of all effects of mprotect.
[`__split_vma` in `kernel/mm/vma.c`](../../kernel/mm/vma.c) copies the VMA,
obtains another file reference, adjusts offsets and invokes its open hook.
In that same source, `can_merge_remove_vma` refuses removing a VMA during
merging when it has a close hook. These retained original close operations
therefore prevent the restored parts from coalescing. Permissions match again,
but the additional owners survive.

An effect ledger must follow each VMA's retained file and methods through
splitting and partial removal. In the 24 untouched controls, two surviving
pages invoke original fault methods only after the descriptor and first part
have disappeared, with correct page ordinals and offsets. Prefaulted controls
preserve their translations with no new fault. Both states still require
all three close callbacks before the reader's final release. Native control
and writer files independently pin module code; callback-counter visibility
is not a frame-quiescence proof.

The [analysis](../../experiments/proto/mapping-split-owners/analysis.md) and
[48-row CSV](../../experiments/proto/mapping-split-owners/measurements.csv)
cite retained compressed raw at `results/px1-mapping-split-owners-20261010a/`.
Split takes 3.550–16.140 µs, permission restoration 0.680–1.140 µs and final
unmap 11.710–113.160 µs. All surviving fields and 3,072 distinct updated payload
bytes match. Two recorded serial-device messages split row 1; the extractor
joins only their exact recorded fragments in its parsing view, leaving raw
unchanged. The times include scheduling and syscalls, with no guaranteed bounds.
This native control executes no eBPF or replacement and does not generalize
its merge behavior to mappings without close hooks.
