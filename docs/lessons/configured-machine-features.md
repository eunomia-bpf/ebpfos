# Feature selection and the native oracle had to match the guest

A Linux assembly body may depend on boot CPU features. Comparing or lowering the wrong alternative can change semantics; an unsupported native instruction cannot supply an execution oracle.

## What happened

[Canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) record feature-aware section repair in October. The [opcode archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md) retains OSPKE=0 specialization and unknown/dynamic-query exclusions. The [file-assembly archive](../history/2026-10-10-p-asm-files-rounds.md) records a KVM CPU rejecting the original AVX512 oracle with an illegal instruction. The instruction’s compiled form alone was therefore not a paired execution result.

## Root cause

Inference: source availability and encoding validity were being asked to stand in for the actual configured machine path.

## Options and trade-offs

Specializing known image feature values can remove unreachable alternatives and improve code, but assumptions must match the runtime and changes require retirement/recompilation. Leaving dynamic features intact preserves fidelity with more control flow. Using a different CPU oracle may provide diagnostic semantics but is not the same-machine performance comparison. Correct feature/section interpretation costs effort and fits P4/P8.

## Decision and rule location

[Design Compilation and P4](../design.md) require configured section semantics and same-source native differential evidence; specialization assumptions follow Per-process kernels level 1.

## Notice it early

Record actual guest features and selected alternatives. Preserve native illegal-instruction failures and withhold execution claims when the oracle never ran.

## Related lessons

[nontext sections](nontext-sections.md), [assembly stack and vectors](assembly-stack-and-vectors.md), [measurement identity drift](measurement-identity-drift.md).
