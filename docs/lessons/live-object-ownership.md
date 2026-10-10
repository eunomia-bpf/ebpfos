# Redirecting methods did not transfer a live object

Switching an ops pointer or reaching a callback does not show that a component owns the object’s entire state, concurrent operations, callbacks and eventual retirement.

## What happened

The [phase record](../history/2026-06-to-09-phases.md) distinguishes the 2026-08-15 synthetic CELL from the already-open tmpfs experiment. [55197fe6](https://github.com/eunomia-bpf/ebpfos/commit/55197fe6) and `5e06b5e` recorded bounded read/write migration with hand-written providers, raw `results/streaming-v3-kvm-20260815T205139Z/`. The [retired takeover records](../history/toolchain-before-end-state/retired-takeover/experiments/) cover file, network, block, memory and device routes with explicit boundaries. [Abandoned paths](../history/2026-10-01-abandoned-paths.md) retired the manual components; [October removal](../history/2026-10-06-transitional-removal.md) retired native-object takeover routes.

The 2026-10-01 [E1 routed differential](../history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md) exposed poll mask `0x4` versus native `0x5` while poll still ran natively against the original pipe. Routing the extracted poll body to the persistent constructed pipe repaired that mismatch. An EOF control also needed initial `r_counter`/`w_counter` equal to one. The final 100-operation seed-7 trace and focused EOF trace matched in four-vCPU KVM, but the harness constructed an empty, single-handle object rather than transferring live Linux state. Raw: `results/e1-lease-20261001/{diff-short2,diff-100-guest,diff-edge-guest}/`. Inference: splitting operations across two state instances preserved method signatures while changing the object protocol. Early controls must include poll/EOF/close and the exact state instance each method observes; bounded matching does not establish automatic ownership or exhaustive concurrency.

## Root cause

Inference: narrow method coverage and publication evidence could be generalized beyond the actual object protocol. Manual providers demonstrated a scoped replacement result but not automatic compilation of Linux.

## Options and trade-offs

A bounded provider demo gives useful migration and rollback oracles cheaply, but cannot establish the source closure or complete subsystem ownership. Native-object routes preserve existing object identity while increasing integration and retirement work. Compiling the actual source and its effect/lifetime protocols is harder; it preserves Linux behavior and fits design P2/P5. Keeping data in place avoids staging cost, but migration and concurrent access still need proof.

## Decision and rule location

[Design Components, data and versions and Safety](../design.md) governs typed data, effect rebinding and quiescence. Native-object takeover routes appear only in history.

## Notice it early

Inventory all readers, writers, operations and deferred effects, including teardown. State exactly which original object and operations a KVM run exercised.

## Related lessons

[function type safety units](function-type-safety-units.md), [effect ledger retirement](effect-ledger-retirement.md), [switching rollback state](switching-rollback-state.md).
