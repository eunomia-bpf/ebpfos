# Removing an architecture required removing its consumers

A design pivot is incomplete if runners, defaults, generated bindings or libraries can still invoke the old mechanism. Cleanup needs a consumer audit as well as file deletion.

## What happened

An earlier consumer omission appeared on 2026-10-02: [2edf90a1](https://github.com/eunomia-bpf/ebpfos/commit/2edf90a1) deleted the unused image-digest implementation, while char/net/veth differential scripts still linked `cmd/ebpfos-sha256.c` and failed to compile. [897b12a7](https://github.com/eunomia-bpf/ebpfos/commit/897b12a7) removed those inputs and records a fresh dummy-device KVM differential with zero divergences, raw `results/omp-reverify-dummy-20261002T215825Z/`. On 10-03 [d77df297](https://github.com/eunomia-bpf/ebpfos/commit/d77df297) found that the driver dependency scan also missed vanished Python and shell inputs because it searched only C/header/archive references; its missing-helper negative control repaired that scanner. These were consumer/build failures, not source-function verifier rejections.

[4fc6ead1](https://github.com/eunomia-bpf/ebpfos/commit/4fc6ead1) made the design end-state-only on 2026-10-06. The [removal record](../history/2026-10-06-transitional-removal.md) lists native services, entries, slot interfaces, fallback, generators and arena adapters, then records residual removals through 2026-10-07. Inventory `0cba2c9d` preceded authorized stopped-lane cleanup; kernel `f8a56e728` removed a libbpf component-arena unmapping adapter and was pushed before the parent gitlink. The record distinguishes zero cleanup admission gain from separately executed source pilots.

On 2026-10-10 the remaining [atomic raw-hook report](../history/2026-10-10-u-imports-rounds.md#atomic-raw-hook-report-before-historical-relocation) still presented a next native-route admission step and linked a missing `raw_component_load.c`. The [removal record](../history/2026-10-06-transitional-removal.md) already named that loader as removed. Cleanup retained the complete report and original-commit source link, leaving a short historical notice at the reader path. This is documentation repair, with zero admission gain or new execution.

The [whole October 1 K delta](https://github.com/eunomia-bpf/ebpfos/blob/554d10ef3b23855b2509b8b05cb8946f600d1532/configs/KERNEL-DELTA.md) and [K status](https://github.com/eunomia-bpf/ebpfos/blob/554d10ef3b23855b2509b8b05cb8946f600d1532/configs/STATUS.md) retain an earlier consumer failure after 6c54c861 removed the successor pipeline: `tests/component-closure-entrypoints/run-kvm.sh package` still imported target_successor_runtime.py and failed before boot. Raw `results/K-2026-10-01/component-package.log` is separate from the passing four-vCPU dispatch fixture at `results/K-2026-10-01/component-dispatch-94afd.log`. The latter tested both routes and retention of the predecessor on refused replacement; it did not retroactively execute the failed package mode. The same day [d9099334](https://github.com/eunomia-bpf/ebpfos/commit/d90993348b910f2ff18cd76d4b04b6babd7ff55d) replaced the non-tail caller's deleted-generator dependency with retained C source and accepted an explicit canonical IR path without the removed manifest. That source repair is not itself a new execution claim. The K status still assigned removal/rewrite of the obsolete package runner as pending at that snapshot.

## Root cause

Inference: stale runnable recipes and adapters preserved architectural intent after the core implementation was deleted. Concurrent foreign edits also required explicit inventories rather than blanket deletion.

The retained wrapper's Python import survived deletion of its producer. Inference: removing the main generator path did not close every mode-specific launcher dependency. Another independently working mode did not cover the stale one. [Recorded pre-boot failure](https://github.com/eunomia-bpf/ebpfos/blob/554d10ef3b23855b2509b8b05cb8946f600d1532/configs/KERNEL-DELTA.md), [retained-source repair](https://github.com/eunomia-bpf/ebpfos/commit/d90993348b910f2ff18cd76d4b04b6babd7ff55d).

## Options and trade-offs

Keeping old paths eases historical reproduction but risks accidental product restoration and ongoing maintenance. Archiving documentation and leaving code in Git history preserves evidence with less active ambiguity. Deleting consumers requires careful source and launcher review; retaining generic analyses, compiled runtime algorithms and KOperations avoids wasting useful work. Cleanup changes no verifier semantics and makes no performance claim.

Restoring the successor module would make that wrapper runnable while reintroducing the retired architecture. Removing the obsolete mode or rewriting its fixture from retained source costs focused test/orchestration work and preserves a meaningful control. Using the independent dispatch fixture supplied bounded substrate evidence, but cannot stand in for the failed package-mode run or a compiled Linux closure. The historical repair changes no stock safety rule and measures no performance improvement; today's compiled runtime must use the end-state architecture. [Whole K handoff](https://github.com/eunomia-bpf/ebpfos/blob/554d10ef3b23855b2509b8b05cb8946f600d1532/configs/STATUS.md), [actual caller-source change](https://github.com/eunomia-bpf/ebpfos/commit/d90993348b910f2ff18cd76d4b04b6babd7ff55d).

## Decision and rule location

[Design Not part of the design](../../docs/design.md) is the architectural exclusion; [AGENTS.md](../../AGENTS.md) governs explicit staging and protection of other agents’ edits. Archived reports are evidence, not active recipes.

## Notice it early

Trace defaults, includes, environment options, library adapters and untracked files after a pivot. Attribute cleanup as cleanup; do not credit unrelated compiler gains.

Inspect every retained runner mode for Python imports, manifests and generated inputs after deleting a pipeline. Distinguish a failure before VM launch from a guest/compiler/verifier outcome, and retain each mode's own evidence. [October 1 stale-package-mode record](https://github.com/eunomia-bpf/ebpfos/blob/554d10ef3b23855b2509b8b05cb8946f600d1532/configs/KERNEL-DELTA.md).

## Related lessons

[product generators](product-generators.md), [native imports](native-imports.md), [two pipelines](two-pipelines.md).
