# An old failure row predicted a gain the current baseline already had

A previous whole-image failure is a useful lead, but intervening generic compiler repairs can remove it before another rule is tried. Counting the candidate's accepted target as a new gain without measuring the current baseline credits work that was already done.

## What happened

On 2026-10-10 [83770964](https://github.com/eunomia-bpf/ebpfos/commit/83770964) recorded `bpf_opcode_in_insntable` as an unbounded-offset failure in an older WK table. A proposed dense homogeneous storage-view rule removed its table load and passed 1,112 host pairs. After the [narrow-argument driver](narrow-scalar-differential-driver.md) was repaired, the current baseline already admitted the unchanged original function following the prior scalar-extension repair: six body slots, twelve processed verifier instructions.

The original baseline matched all six observed words for 4,096 separate native/BPF KVM inputs covering all 256 byte values. The candidate was withheld and never executed in KVM; no further compiler rule or target admission gain was committed. Evidence: `results/v-selected-tables-20261010.tar.gz`, `summary.json`, `differential-baseline/`, `candidate.patch`, `views/summary.json`, and the [frozen type-rule report](https://github.com/eunomia-bpf/ebpfos/blob/83770964/experiments/v-verifier/WHOLE-IMAGE.md).

## Root cause

The expected gain used an old failure state rather than the current compiler's actual target verdict. The recorded baseline attributes its success to the existing scalar-extension repair, not the new table-view candidate. Host equality and a removed load do not establish incremental admission gain.

## Options and trade-offs

Working directly from old rows is cheap but can spend compiler effort on resolved barriers. Comparing the current baseline with the candidate on the same source and stock image costs a focused replay and prevents false credit. A zero-admission candidate could still warrant a separate measured performance case, but no candidate timing was recorded here. Promoting its host comparison to a KVM or whole-image result would misstate evidence. Keeping the candidate as a diagnostic preserves the work without changing Linux semantics or stock limits, in line with [Design P2/P4/P9 Measurement](../../docs/design.md).

## Decision and rule location

[Implementation workstream rules](../history/2026-10-25-implementation-before-organization.md#current-phase-whole-image-batch-failures-fixed-by-cluster) own expected gain from WK rows and the measured whole-image working loop. V withheld this compiler candidate and committed the harness repair. The rule is not another mandatory provenance or admission gate.

## Notice it early

Before crediting an isolated repair, replay the named target with the current baseline and record intervening relevant rules. Distinguish host equality, original-body success and a genuine before/after gain.

## Related lessons

[Zero-gain probes](zero-gain-probes.md), [scalar entry extension](scalar-entry-extension.md), [narrow scalar driver](narrow-scalar-differential-driver.md), [measurement identity drift](measurement-identity-drift.md), [partial stock scope](partial-stock-cohort-scope.md).
