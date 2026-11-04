# Renaming an unchanged protocol would reset its attempt history

A new target or result-family name does not make an unchanged experiment scientifically distinct. It can conceal the number and sequence of failed attempts under a predeclared stopping rule.

## What happened

The July 29 [checkpoint requalification review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-checkpoint-restore-requalification-plan-review.md) rejected a new one-attempt protocol after three original failures. The [proposal](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-checkpoint-restore-requalification-plan.md) preserved DMTCP source, conditions, lifecycle, oracle and timeouts; all failures occurred before focal outcomes, but a new name would still be attempt four of that lineage. No requalification code or guest root was created. The original raw roots remain results/experiments/checkpoint-restore-preflight/20260728T232936Z/, 20260728T233617Z/ and 20260729T001040Z/.

## Root cause

The proposal treated infrastructure repair and renaming as a new scientific contract although its tested question and operation sequence were unchanged.

## Options and trade-offs

Keep the same lineage and report repairs/retries explicitly, at modest record-keeping effort. A real new source behavior or changed question can justify a separate experiment when differences are stated. Predeclared stopping can prevent outcome-driven selection, but arbitrary caps also leave deterministic harness defects unrepaired and establish no safety property. Today’s already-authorized repository work follows current AGENTS precedence; the retired three-attempt cap is not a new permission requirement. No rename establishes Linux fidelity, stock admission or speed.

## Decision and rule location

The historical proposal was rejected and its focal execution remained unproved. [AGENTS.md Precedence and Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own current authorization and honest lineage; [operator words](../../docs/user-instruction.md) retain the historical context.

## Notice it early

Compare the source, workload, conditions and oracle before classifying a renamed target as new. Preserve every attempted root and distinguish a repaired harness from a changed hypothesis.
