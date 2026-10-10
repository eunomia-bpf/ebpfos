# Early exec errors retain an inherited mapping's future methods

The [native KVM prototype](../../experiments/proto/scm-rights-cycle-mapping-exec/README.md)
removes all reader descriptors and queued owners, unmaps in the parent and
keeps a reader only through its child's inherited mapping. All 16 successful
exec cases release that last mapping and reader before the new program reports,
while the child stays alive. All 32 missing-path and invalid-format attempts
return ENOENT or ENOEXEC and retain one reader and VMA through a further
30.107–35.845 ms hold. Untouched failure cases invoke original fault methods
afterwards; prefaulted controls keep their translations without another fault.
All 1,024 updated payload bytes and both layout fields match.

The trap is treating any exec attempt as removal of old mapping effects.
Successful exec replaces the address space independently of descriptor flags.
These early failures preserve mapping ownership and future callbacks even
when there is no reader descriptor. Existing file and mapping operations must
remain callable until their actual last owner disappears. An effect ledger
cannot infer that disappearance from an attempted exec or a changed task view.

[`exec_mmap` in `kernel/fs/exec.c`](../../kernel/fs/exec.c) puts the old address
space; [`mmput` in `kernel/kernel/fork.c`](../../kernel/kernel/fork.c) and
[`exit_mmap` in `kernel/mm/mmap.c`](../../kernel/mm/mmap.c) remove its VMAs.
[`remove_vma` in `kernel/mm/vma.c`](../../kernel/mm/vma.c) calls the retained
close hook before putting the file. The tested returned errors happen before
address-space replacement. Errors past `begin_new_exec`'s point of no return
are fatal and are outside this control; retention is not asserted for them.

The [analysis](../../experiments/proto/scm-rights-cycle-mapping-exec/analysis.md)
and [48-row CSV](../../experiments/proto/scm-rights-cycle-mapping-exec/measurements.csv)
cite compressed raw under `results/px1-scm-rights-cycle-mapping-exec-20261010a/`.
Successful cleanup is observed by the received new-image report,
0.687–9.643 ms after the parent trigger; this includes IPC and startup rather
than measuring isolated cleanup cost. Explicit failure-case unmap takes
15.310–111.670 µs. All 96 objects are freed. Parent control and writers
independently pin native module code. There is no eBPF replacement or frame
quiescence proof, and no guaranteed timing bound.
