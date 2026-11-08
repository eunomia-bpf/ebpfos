# Declared preemption analysis — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

This is a compiler diagnostic correction, not an idiom admission or rollout.
Transitional removal remains complete at `a2df0567`; the kernel stays clean
at `e5604910b`. Native caller helpers and lock-wrapper registrations stay
removed. The end-state lock producer/context mapping remains open.

The retained C++ `u-entry-context` analysis previously treated any external
declaration, assembly call and numeric helper call as effect-free. It could
therefore report a balanced context without examining the actual operation.
It also bypassed a compiled definition named like a stock preemption primitive.

Unresolved callees, callbacks, numeric helper IDs, nonempty assembly and
unrecognized intrinsics now leave the declared-call summary unresolved.
Recognized primitive declarations require the exact void/no-argument signature;
compiled definitions are traversed. Direct aliases resolve to their actual
compiled definitions. Empty compiler barriers and explicitly listed
debug/lifetime/memory intrinsics contribute no declared preemption calls.
The unused return-conditioned balancing analysis is removed.

The output is named `declared_preemption`, explicitly distinguishing it from
a complete hardware/source-context proof. Source counter writes, IRQ state,
CPU affinity and arbitrary machine effects are outside that summary; even a
zero delta cannot grant sleeping permission or prove a lock protocol.
The pass returns `PreservedAnalyses::all()` and never emits or balances calls.

Original bodies come from saved matching LLVM IR
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. Only these three roots
were extracted: callees remain declarations, so this is deliberately **not**
a closed component or a compilation/admission result.

| Actual configured source root | Prior declared-call summary | Corrected summary |
| --- | --- | --- |
| `_raw_spin_lock` | `delta=0 minimum=0` | Unresolved |
| `_raw_spin_unlock` | `delta=0 minimum=0` | Unresolved |
| `mutex_trylock` | Unresolved | Unresolved |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-context-diagnostic-20261007.tar.gz (record)](../../history/data/u-context-diagnostic-20261007.tar.gz.md).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#context-diagnostic).
