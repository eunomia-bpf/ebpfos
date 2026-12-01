# Reversing a permission change need not undo a mapping split

Counting only original mmap calls misses owners created by VMA splitting. Restoring the old permissions can leave those additional file references and original callbacks alive, so neither permission equality nor one partial unmap authorizes retiring the mapping's methods. [Source explanation and cases](../../experiments/proto/archive/process-versions/mapping-split-owners/analysis.md).

## What happened

On 2026-10-10 [ec559d54](https://github.com/eunomia-bpf/ebpfos/commit/ec559d5488e59497c3489753c831ae9bd49a8d98) published 48 native C-module/static C++17-client cases, using four-vCPU/512-MiB KVM, QEMU 8.2.2, GCC/G++ 13.3.0, GNU ld 2.42 and dirty native Linux `7.1.8 #63`. No compiler transformation, BPF load or component switch is tested. [Full identities](../../experiments/proto/archive/process-versions/mapping-split-owners/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-split-owners/README.md)
maps one reader's three pages and closes its descriptor. Changing the middle
page to `PROT_NONE` adds two VMA holders; restoring `PROT_READ` leaves all
three. Every tested unmap order reduces holders through two, one and zero.
Original fault and close methods remain valid on surviving portions; only
the last unmap permits reader-file release. All 48 cases pass, with all 144
mapping opens/closes balanced and all 144 pages freed.

## Root cause

The trap is counting mapping effects by original mmap calls or treating
permission restoration as the inverse of all effects of mprotect.
[`__split_vma` in `kernel/mm/vma.c`](../../kernel/mm/vma.c) copies the VMA,
obtains another file reference, adjusts offsets and invokes its open hook.
In that same source, `can_merge_remove_vma` refuses removing a VMA during
merging when it has a close hook. These retained original close operations
therefore prevent the restored parts from coalescing. Permissions match again,
but the additional owners survive.

## Options and trade-offs

Recording only mmap and whole-range unmap is inexpensive but loses Linux's split/open/close effects. Following each actual VMA, retained file and method through split and partial removal costs source analysis and runtime bookkeeping while preserving page offsets and final release. Forcing merge to make permission restoration an inverse would change the close-hook contract shown here. Whole-object draining can avoid live migration complexity but stops surviving users; replacing methods in place instead needs compatible fault/page/close state and type-epoch quiescence. This native test prices none of those switching choices and establishes no verifier admission for their compiled code. These choices must satisfy [Design Safety and object-selected views](../../docs/design.md), not replace the source's ownership discipline with a permission predicate.

## Decision and rule location

An effect ledger must follow each VMA's retained file and methods through
splitting and partial removal. In the 24 untouched controls, two surviving
pages invoke original fault methods only after the descriptor and first part
have disappeared, with correct page ordinals and offsets. Prefaulted controls
preserve their translations with no new fault. Both states still require
all three close callbacks before the reader's final release. Native control
and writer files independently pin module code; callback-counter visibility
is not a frame-quiescence proof.

The obligation lives in [Design Safety](../../docs/design.md): effect removal and code/data retirement follow actual owners and in-flight calls. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns semantic fidelity and honest evidence. The fixture observes source behavior; it does not implement the end-state ledger or prove arbitrary VMA lifetime.

## Notice it early

Compare VMA counts and original open/close/fault callbacks after splitting, restoration and every partial unmap, testing all removal orders. Keep untouched and prefaulted pages distinct and check each surviving page's ordinal and original view. The [48-case extract](../../experiments/proto/archive/process-versions/mapping-split-owners/measurements.csv) catches persistent splits without mistaking callback counters for returned frames.

The [analysis](../../experiments/proto/archive/process-versions/mapping-split-owners/analysis.md) and
[48-row CSV](../../experiments/proto/archive/process-versions/mapping-split-owners/measurements.csv)
cite retained compressed raw at `results/px1-mapping-split-owners-20261010a/`.
Split takes 3.550–16.140 µs, permission restoration 0.680–1.140 µs and final
unmap 11.710–113.160 µs. All surviving fields and 3,072 distinct updated payload
bytes match. Two recorded serial-device messages split row 1; the extractor
joins only their exact recorded fragments in its parsing view, leaving raw
unchanged. The times include scheduling and syscalls, with no guaranteed bounds.
This native control executes no eBPF or replacement and does not generalize
its merge behavior to mappings without close hooks.

## Related lessons

[Mapped readers](scm-rights-lifetimes.md#px1-scm-rights-cycle-mapped-reader), [inherited mappings](scm-rights-lifetimes.md#px1-scm-rights-cycle-inherited-mapping), [exec outcomes](scm-rights-lifetimes.md#px1-scm-rights-cycle-mapping-exec), [effect-removal order](px1-effect-removal-order.md), [performance attribution](performance-attribution.md).

## Reusing a split boundary bypassed the policy test, 2026-10-16

The [PP fork run](../archive/experiments/pp-process-versions/fork-analysis.md)
repeated this trap: a successful `mprotect` followed by protection restoration
left the close-hook VMAs split. After rebinding, a request at those same
boundaries succeeded without needing `__split_vma` or its `may_split` callback.
The direct callback measurement already returned the new policy's correct
answer; treating the syscall as a fresh policy decision was the test error.
The first native run stops after four complete cases; no compiled arm runs.
Raw: `results/pp-fork-20261016-01/`.

Each corrected observation uses disjoint interior boundaries, retaining the
original VMA base separately to check fork inheritance. Permission restoration
still follows Linux's original behavior. The next separate native/compiled
KVM pair passes all216 decision requests per guest, without kernel, policy,
verifier or JIT changes. Raw: `results/pp-fork-20261016-02/` and the linked
analysis/CSV. When testing a split policy repeatedly, ensure the next request
actually needs a split; equal protection or a successful syscall alone does
not establish that the policy ran.

## File construction can own mapping operations, 2026-10-16

The [PP file-construction experiment](../archive/experiments/pp-process-versions/factory-analysis.md)
moves attachment into the file's mmap constructor. A newly created diagnostic
regular-file object captures its immutable process view. Its original Linux
mmap preparation still runs, then supplies the object's own operations. Later
mappings and receivers use that file's version, rather than the current task's
selection. Linux's ordinary `vm_file` references preserve the table and complete
verified graph across splits, fork, descriptor closure and parent unmap; no
extra VMA open/close lease callbacks are needed on this route.

Source review exposes a second lifetime boundary: `__fput` calls `release`,
then reads `file->f_op` again for `fops_put`. An operation table freed inside
release would therefore die too early. The diagnostic file-operations table
has static storage; only its per-file mapping table and view lease are freed
on final release, when all VMAs have dropped that file. This is a source-derived
requirement, not a reproduced use-after-free fault.

The factory reopens the actual inode with the source descriptor's access flags
through normal VFS open handling. It preserves the path, page cache and original
non-mmap operations. Its source class is ramfs, whose methods have no private
open/release state to replace. Generalizing to another file class requires
preserving that class's private data and lifecycle, not merely copying its
function pointers. Read-only construction must not grant shared writable mmap
or write access. The linked KVM evidence separates this diagnostic constructor
from generic compiler attachment and task-entry routing; no policy-call lookup
or runtime admission check is introduced.
