# A two-digit writer label violated the workload’s fixed record format

A failing correctness oracle can originate in invalid new fixture data before the new mechanism is exercised. A declared fixed-width record must be constructed consistently at boundary identifiers.

## What happened

The [2026-08-18 lineage result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-lineage-retirement-result.md) records an invalid two-digit writer identifier in new test data. The [08-21 checkpoint restore result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-checkpoint-restore-result.md), `aaf8c1a7`, preserves preflight b missing its restore marker for the same format mistake; corrected one-digit data produced preflight c and the clean run. Raw `results/split-checkpoint-restore-preflight-20260821b/` and `results/split-checkpoint-restore-committed-20260821a/`.

## Root cause

The test added identifiers outside the frozen record encoder’s one-digit domain, as the result documents state.

## Options and trade-offs

Keeping the declared format makes the targeted experiment comparable at little effort. Widening it can be legitimate but changes payload offsets and every decoder/oracle, requiring a revised comparison. Accepting malformed records hides a fixture error. None of these fixture choices changes stock verifier semantics or proves Linux workload performance.

## Decision and rule location

[AGENTS.md honest execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) separate fixture/setup failures from source behavior. These fixture mistakes were repaired.

## Notice it early

Check encoded byte length and decoder round-trip at identifier boundaries before boot. Preserve failed raw attempts and identify the last executed phase.
