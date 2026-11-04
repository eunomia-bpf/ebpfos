# Scheduling-call continuation census — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**200 selected direct-call sites in 183 original IR functions; 1423 live-across SSA occurrences, including 1128 pointers.** These are continuation obligations to investigate, not certified restart points. At census time closure admission was 63/21,462; see [STATUS.md](STATUS.md) for the current join. Complete subsystems and concurrent KVM switches remain zero.

`wait_liveness.cpp` is a read-only LLVM18 pass on the saved canonical `20261006-2d3e88d9f/linked-ir.bc`. It selects sixteen explicitly declared scheduling primitive names, resolving aliases/casts and retaining compiler suffixes in the output. Selection does not establish sleep permission, a wait predicate or actual suspension. Calls to `__schedule` and preemption paths are counted separately from task/timeout APIs.

Backward SSA liveness reaches a finite fixed point over the CFG. Instruction results kill their prior definition; operands generate uses; PHI inputs belong to their predecessor edges. At a selected call, the report records live-after local SSA values except that call's result, which does not exist before it returns. Call arguments and a used return value are recorded separately. These sets include syntactic uses on every CFG path, without infeasible-path pruning or semantic dead-code reasoning.

Constants/globals are not caller-local SSA values. Dominating allocas are listed separately: dominance does not establish live memory, lifetime, escape or an allocation that must be migrated. Debug names are partial location labels; an opaque pointer type is not a BTF object type, bounds, ownership or a relocatable handle. Tail-call markers are LLVM hints, not a guarantee that an old frame is gone.

No transitive/indirect suspension proof, live object graph, stack-byte liveness, register-frame ABI, lock/IRQ permission, pending event/effect inventory, progress abstraction, migration, waiter release or drain certificate is inferred. Absence from this selected inventory cannot establish a nonblocking function. The pass produces no executable code and changes no lowering or runtime.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-wait-liveness-20261007`, [results/m2-bitmap-write-round-20261007.tar.gz](../../results/m2-bitmap-write-round-20261007.tar.gz), [results/m2-wait-liveness-20261007.tar.gz](../../results/m2-wait-liveness-20261007.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#wait-continuations).
