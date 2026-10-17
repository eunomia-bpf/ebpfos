# Early exec errors retain an inherited mapping's future methods

An attempted exec is not evidence that old mapping effects disappeared. Successful address-space replacement and returned early errors have different ownership outcomes, even after reader descriptors and socket queues are gone. Retiring the old methods on the attempt would invalidate a surviving VMA's later fault or close. [Source and measured outcome matrix](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/analysis.md).

## What happened

On 2026-10-10 [7f4ad513](https://github.com/eunomia-bpf/ebpfos/commit/7f4ad51398bdc51e913287c9e557b130684fbaba) published 48 cases on native Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, four-vCPU/512-MiB KVM, QEMU 8.2.2, GCC/G++ 13.3.0 and GNU ld 2.42. A C module and static C++17 client instrument file/VMA ownership; this is no eBPF execution or replacement. [Identities and setup](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/README.md)
removes all reader descriptors and queued owners, unmaps in the parent and
keeps a reader only through its child's inherited mapping. All 16 successful
exec cases release that last mapping and reader before the new program reports,
while the child stays alive. All 32 missing-path and invalid-format attempts
return ENOENT or ENOEXEC and retain one reader and VMA through a further
30.107–35.845 ms hold. Untouched failure cases invoke original fault methods
afterwards; prefaulted controls keep their translations without another fault.
All 1,024 updated payload bytes and both layout fields match.

## Root cause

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

## Options and trade-offs

Treating exec entry or a task-view change as retirement is cheap and loses Linux's retained-file semantics on returned errors. Waiting for actual removal of each VMA preserves original layout and callbacks, at the effort of following the source ownership graph; it adds no ordinary-call counter or native coexistence route. Globally draining every process would simplify lifetime reasoning but obstruct unrelated tasks and still needs callback/frame quiescence. Migrating a retained mapping could support replacement, but requires compatible page contents, fault/close operations and all live users in the type epoch; this control demonstrates none of those migration conditions. The measured syscall/IPC intervals price no replacement algorithm. [Design Safety and object-bound views](../design.md), [bounded source control](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/analysis.md).

## Decision and rule location

Retain a mapping's original operations until its actual ownership ends; distinguish successful exec, returned early errors and fatal later errors. [Design Safety and per-process kernels](../design.md) owns effect removal, type epochs and object-selected methods; [AGENTS.md](../../AGENTS.md) owns faithful compilation and execution claims. This lesson records an obligation, not an implemented compiled effect ledger.

## Notice it early

After closing descriptors and removing queued owners, inspect both the object and inherited VMAs before and after each exec outcome. Test untouched and prefaulted pages separately: zero new faults in a warm control does not mean methods can retire. The [analysis and CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/analysis.md) retain these distinctions, original-view payload checks and unreached-step zero markers.

The [analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/analysis.md)
and [48-row CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/measurements.csv)
cite compressed raw under `results/px1-scm-rights-cycle-mapping-exec-20261010a/`.
Successful cleanup is observed by the received new-image report,
0.687–9.643 ms after the parent trigger; this includes IPC and startup rather
than measuring isolated cleanup cost. Explicit failure-case unmap takes
15.310–111.670 µs. All 96 objects are freed. Parent control and writers
independently pin native module code. There is no eBPF replacement or frame
quiescence proof, and no guaranteed timing bound.

## Related lessons

[Inherited mapping ownership](px1-scm-rights-cycle-inherited-mapping.md), [mapped readers after collection](px1-scm-rights-cycle-mapped-reader.md), [mapping splits](px1-mapping-split-owners.md), [retained reader files](px1-scm-rights-cycle-retained-reader.md), [performance attribution](performance-attribution.md).
