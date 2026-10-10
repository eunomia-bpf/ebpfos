# Removing an architecture required removing its consumers

A design pivot is incomplete if runners, defaults, generated bindings or libraries can still invoke the old mechanism. Cleanup needs a consumer audit as well as file deletion.

## What happened

An earlier consumer omission appeared on 2026-10-02: [2edf90a1](https://github.com/eunomia-bpf/ebpfos/commit/2edf90a1) deleted the unused image-digest implementation, while char/net/veth differential scripts still linked `cmd/ebpfos-sha256.c` and failed to compile. [897b12a7](https://github.com/eunomia-bpf/ebpfos/commit/897b12a7) removed those inputs and records a fresh dummy-device KVM differential with zero divergences, raw `results/omp-reverify-dummy-20261002T215825Z/`. On 10-03 [d77df297](https://github.com/eunomia-bpf/ebpfos/commit/d77df297) found that the driver dependency scan also missed vanished Python and shell inputs because it searched only C/header/archive references; its missing-helper negative control repaired that scanner. These were consumer/build failures, not source-function verifier rejections.

[4fc6ead1](https://github.com/eunomia-bpf/ebpfos/commit/4fc6ead1) made the design end-state-only on 2026-10-06. The [removal record](../history/2026-10-06-transitional-removal.md) lists native services, entries, slot interfaces, fallback, generators and arena adapters, then records residual removals through 2026-10-07. Inventory `0cba2c9d` preceded authorized stopped-lane cleanup; kernel `f8a56e728` removed a libbpf component-arena unmapping adapter and was pushed before the parent gitlink. The record distinguishes zero cleanup admission gain from separately executed source pilots.

On 2026-10-10 the remaining [atomic raw-hook report](../history/2026-10-10-u-imports-rounds.md#atomic-raw-hook-report-before-historical-relocation) still presented a next native-route admission step and linked a missing `raw_component_load.c`. The [removal record](../history/2026-10-06-transitional-removal.md) already named that loader as removed. Cleanup retained the complete report and original-commit source link, leaving a short historical notice at the reader path. This is documentation repair, with zero admission gain or new execution.

## Root cause

Inference: stale runnable recipes and adapters preserved architectural intent after the core implementation was deleted. Concurrent foreign edits also required explicit inventories rather than blanket deletion.

## Options and trade-offs

Keeping old paths eases historical reproduction but risks accidental product restoration and ongoing maintenance. Archiving documentation and leaving code in Git history preserves evidence with less active ambiguity. Deleting consumers requires careful source and launcher review; retaining generic analyses, compiled runtime algorithms and KOperations avoids wasting useful work. Cleanup changes no verifier semantics and makes no performance claim.

## Decision and rule location

[Design Not part of the design](../design.md) is the architectural exclusion; [AGENTS.md](../../AGENTS.md) governs explicit staging and protection of other agents’ edits. Archived reports are evidence, not active recipes.

## Notice it early

Trace defaults, includes, environment options, library adapters and untracked files after a pivot. Attribute cleanup as cleanup; do not credit unrelated compiler gains.

## Related lessons

[product generators](product-generators.md), [native imports](native-imports.md), [two pipelines](two-pipelines.md).
