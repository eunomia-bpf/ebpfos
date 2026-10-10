# The declared-input map could not hold the planned workload

A workload can be correct at small scale while its policy representation cannot encode the full planned input set. A preflight that only runs the smallest case misses that capacity mismatch.

## What happened

The July 29 [Bazel RQ2 plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-build-action-rq2-plan-review.md) found the old map’s 256 entries insufficient for two actions with 2048 declared inputs each. The [repaired plan](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-build-action-rq2-experiment-plan.md) required an 8192-entry dedicated map and insertion/readback/clear of 4096 distinct entries before the 64-input preflight workload. The defect was found in planning; this source does not report a formal large-scale map-insertion failure.

## Root cause

The plan scaled input count without scaling or checking the actual policy data structure and its per-action population.

## Options and trade-offs

Allocate sufficient map capacity and test the real maximum population at added memory/update cost. Smaller declared limits are legitimate only if the workload and claim are narrowed explicitly. Silent omission or merging of rules changes input visibility and Linux behavior. A different representation can reduce memory but requires equivalent lookup semantics and stock-safe bounds. Today’s compiler/runtime must retain the actual owning data structures; this custom-hook fixture supplied no admission or performance completion for the product.

## Decision and rule location

The historical plan added a maximum-population capacity probe. [Design Components and Measurement](../design.md) owns data and full-scale observation; [AGENTS.md](../../AGENTS.md) prohibits weakening semantics to fit an experiment.

## Notice it early

Compute the population from all simultaneous actions, then insert and verify that many distinct decisions before timing. Confirm cleanup restores empty occupancy.
