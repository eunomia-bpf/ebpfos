# Native retry keeps a byte address rather than a conceptual field

A saved userspace address does not acquire a conceptual field identity when a replacement mapping uses a different layout. Moving that address to the replacement's corresponding field would change Linux's load result. The [native retry control](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md) observes the same numeric address reading a different field's bytes; it performs no BTF migration or pointer-adjusting compiler transformation.

## What happened

On 2026-10-10, [b7d84086](https://github.com/eunomia-bpf/ebpfos/commit/b7d84086) published 32 native KVM cases replacing a three-page file mapping while its original fault slept with a file pin. The old callback resumed through its original file, put the pin and returned `VM_FAULT_RETRY`; all loads then read replacement bytes. Sixteen same-layout cases read the replacement's distinct marker. In sixteen different-layout cases, the old ring magic address at byte zero or linear magic address at byte forty instead named replacement payload, returning the expected repeated-byte word. The pointer was not adjusted to follow magic. [Analysis and 32-row CSV](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md).

The four-vCPU, 512 MiB guest was native Linux 7.1.8 #63 with GCC 13.3.0/GNU ld 2.42. Raw `results/px1-mapping-retry-rebind-20261010a/` retains distinct values, ownership snapshots, native methods, TSC diagnostics and exact serial reconstruction. All 64 objects, 192 pages and 32 file pins were released. No BPF verifier/JIT, component replacement, migration or old-code reclamation ran. Intentional 10/40 ms gates and scheduling limit timing interpretation. [Identity and limits](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md).

## Root cause

Linux retries the numeric virtual address against the current VMA. The saved file pin protects the entered callback's original endpoint, while the subsequent address lookup can select a different object and layout. A field interpretation cannot be carried from the old mapping to that new lookup solely because the old address originally named magic. This is the measured address-reuse behavior; a hypothetical field-adjusting lowering would contradict it, but no such wrong product lowering was executed. [Source paths and byte comparison](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md).

## Options and trade-offs

Preserving the numeric address and re-finding the mapping follows Linux's actual fault protocol, with its lookup/locking work. Adjusting it to a corresponding field would simplify a conceptual-state view but changes the observed result; retaining the old object for the retry also changes the loaded bytes. A genuine BTF-generated kernel-object migration has a separate retained-field/default contract and must quiesce compatible users; it does not authorize rewriting arbitrary userspace virtual addresses. Distinguishing object references from address lookups costs compiler/runtime analysis, preserves semantic fidelity and fits design P4/P5. Stock pointer typing still needs the actual access contract, and no migration performance or admission gain was measured here. [Design versions, migration and Safety](../../docs/design.md), [native control](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md).

## Decision and rule location

[Design P4 and migration obligations](../../docs/design.md) owns source behavior and supported object-layout changes. Keep native virtual-address relookup distinct from typed-object migration. This lesson states an observed semantic constraint, not a new migration generator, product gate or implemented restart rule.

## Notice it early

Give old and replacement mappings distinct byte values, including layouts whose conceptual field lies at another offset. Compare the exact saved address, the entered callback's object and the final loaded word separately. A return-only or same-layout-only control would miss this distinction. The published fixture includes both layouts and both resident/cold replacement paths; wider copy/migration behavior remains untested. [Case matrix](../../experiments/proto/archive/process-versions/mapping-retry-rebind/measurements.csv).

## Related lessons

[Retry's new mapping](px1-mapping-retry-rebind.md), [file pin versus VMA lifetime](px1-mapping-retry-fault.md), [migration state observations](migration-probe-omitted-copied-state.md), [interior pointers during migration](px1-migration-interior-pointers.md).
