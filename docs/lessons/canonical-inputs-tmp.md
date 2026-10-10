# Canonical inputs disappeared from /tmp

Canonical compiler and execution inputs cannot depend on temporary storage that disappears during a Workspace restart or cleanup.

## What happened

The 2026-10-03 [pre-cut round record](../history/m2-busybox-set-rounds-before-closure-cut.md) says `677feac1` stopped after 800 compiler cases and before KVM when `/tmp` inputs vanished; two rebuilds differed from the manifest. [The 999-cohort archive](../history/m2-busybox-set-999-cohort.md) preserves the surviving exact image and missing original linked IR. [Two-pipeline recipes](../history/m2-busybox-two-pipeline-recipes.md) separately record an earlier raw trace lost on restart. Later pins live under `/workspaces/canonical/`.

The October 4 e35a684a conditional fault-load report had completed all 999 compilation rows but only 200 of the 261 object loads: 68 admitted in those two four-vCPU KVM batches. Its exact matching image and linked IR were deleted from `/tmp/p-atomicxor8-20261003/` before the final 61 loads; available images had different hashes, so the full verifier total remained unknown. The later 0679b774 report records recovery of the exact image and completion of the remaining batch, leaving both sides at 261 compiled/94 admitted. One split console PASS was retried alone and admitted with `LOAD_RESULT 0`. Raw: `results/u-sections-20261003/canonical-conditional/`, including `guests/4/guest.log`. This review did not repeat those loads. [Incomplete whole report](https://github.com/eunomia-bpf/ebpfos/blob/e35a684a/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md), [completed whole report](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md).

## Root cause

Inference: disposable directories were treated as durable experiment inputs. Rebuilding could produce a different configured artifact and could not recover the exact old measurement.

The incomplete report directly identifies deletion of the exact image and IR before the consumer finished; it does not establish who deleted them or why. A different available image could not supply the outstanding same-image result. [Incomplete whole report](https://github.com/eunomia-bpf/ebpfos/blob/e35a684a/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md), [completed whole report](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md).

## Options and trade-offs

Temporary files are cheap and appropriate for disposable derived IR. Copying all canonical assets into every result would resist one deletion but fills shared disk. One durable canonical pin with compact manifests and compressed outputs minimizes space while allowing exact stock and native comparison. Rebuilding is useful for a new baseline, not a retroactive old result. This infrastructure supports P4/P9 without runtime cost.

Keeping one durable canonical input in place prevents this dependency loss without per-run copies. Recovering the identical image allowed the historical remaining loads to finish; loading a different image would create a new baseline. Retaining only the partial table is honest when recovery is impossible, but it leaves the full metric unknown. Storage and orchestration effort protect source/configuration comparability under unchanged stock checks; no runtime speed or compiled Linux execution follows from completing synthetic load probes. [Incomplete whole report](https://github.com/eunomia-bpf/ebpfos/blob/e35a684a/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md), [completed whole report](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md).

## Decision and rule location

[Implementation disk/input policy](../implementation.md) forbids canonical copies; [WK protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) reads persistent pins and stores derived results compressed.

The earlier report withheld its full count; the later report separately recorded recovery and completed loads. [AGENTS.md](../../AGENTS.md) owns shared inputs and honest execution evidence, and [Design Measurement](../design.md) owns matching-source comparisons. The observed interruption was resolved in this run, without retroactively describing the partial snapshot as complete. [Incomplete whole report](https://github.com/eunomia-bpf/ebpfos/blob/e35a684a/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md), [completed whole report](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md).

## Notice it early

Check durability of original IR, BTF, image and trace before a long run. If an exact input is lost, preserve partial evidence and withhold comparable rerun claims.

Track the last consumer of an image and IR before retiring temporary storage. When a batch loses an input, retain its exact completed rows and the pending denominator; complete the old comparison only with the recovered input. [Incomplete whole report](https://github.com/eunomia-bpf/ebpfos/blob/e35a684a/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md), [completed whole report](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md).

## Related lessons

[changed vmlinux](changed-vmlinux.md), [disk pressure](disk-pressure.md), [measurement identity drift](measurement-identity-drift.md).
