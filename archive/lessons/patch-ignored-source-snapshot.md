# A patch command skipped the ignored private source tree

Applying a patch from inside the parent checkout did not ensure that an ignored private source snapshot received it. The experiment could therefore build successfully with the unpatched tool and fail on its old behavior.

## What happened

The 2026-10-05 [M2 6dff handoff](../history/m2-busybox-unified-rounds.md) records `git apply` skipping private archived source, leaving pahole unpatched. Duplicate `init_uts_ns` DATASEC allocations then made the guest reject native BTF with `Invalid offset`. Applying the complete committed patch with `patch` corrected the source. The first bad image/BTF stayed quarantined under `invalid-btf-*`; neither failed image nor cohort was counted. Raw: `results/m2-repin-6dff-20261005.tar.gz`. Cached BTF regeneration was a separate [build-intermediate problem](interrupted-build-intermediates.md).

On 2026-10-06 [4ed6d66d](https://github.com/eunomia-bpf/ebpfos/commit/4ed6d66d) records the same skipped-patch failure in an ignored source snapshot during the PUSHF component fixture. Direct patch application and source-byte comparison corrected it. The [whole fixture record](https://github.com/eunomia-bpf/ebpfos/blob/4ed6d66d/archive/experiments/p-planner/PUSHF-COMPONENT.md) preserves failed attempts separately from its final KVM checks; raw: `results/p-pushf-component-20261006.tar.gz`.

## Root cause

Both records identify source skipped by the Git-aware patch operation inside an ignored snapshot. A successful command invocation was mistaken for a modified source tree; the evidence does not show a compiler or verifier defect caused by the patch itself.

## Options and trade-offs

Applying through the correct repository root works for tracked files. A non-Git patch operation can modify an owned extracted tree but requires checking actual source and rejected hunks. Repeatedly rebuilding unmodified sources wastes time and disk. Checking the specific changed source catches this observed failure without inventing a runtime provenance gate. Correct application preserves the intended Linux implementation and stock verifier target; it supplies no admission or performance by itself.

## Decision and rule location

The historical experiments patched their owned snapshots directly and retained the original failures. [AGENTS.md](../../AGENTS.md) owns shared-checkout protection and real compiler identities; [Design Measurement](../../docs/design.md) owns attributable experiments. The recorded application failures were repaired.

## Notice it early

Read skipped-file output and compare the intended small source changes before building. Separate successful patch application from successful rebuilding of its downstream products.
