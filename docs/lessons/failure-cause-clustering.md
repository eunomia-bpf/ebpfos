# Crossing failure causes with idiom sets hid the largest cluster

Grouping each failure by both its cause and the entire idiom set makes one common problem appear as many small unrelated clusters.

## What happened

[45aaf968](https://github.com/eunomia-bpf/ebpfos/commit/45aaf968) fixes cause-first ranking; the starting lessons records roughly 4,800 unlifted-inline-assembly functions obscured by crossed sets. The [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) preserves normalized causes, raw diagnostic breakdowns and candidate idioms separately. [Idiom census history](../history/m2-busybox-native-route-measurements.md) documents candidate/first-failure disagreements.

## Root cause

Inference: a source pattern annotation was used as part of the causal key although the actual first failure already identified a common compiler barrier.

## Options and trade-offs

Crossed sets support exploratory breakdowns but explode category count and obscure expected gain. Cause-first ranking is cheap, stable and directs effort at a generic compiler rule; retaining idiom breakdowns preserves source context without claiming causal proof. Over-normalizing can merge distinct causes, so original messages remain necessary. No runtime performance changes follow from report regrouping; the fit is P9’s failure-cluster loop.

## Decision and rule location

[Implementation Current phase](../implementation.md) ranks largest clusters; [WK report protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) defines normalized causes.

## Notice it early

A one-page cutoff can hide a required cause even when the full ranking is
correct. The 2026-10-10 WK control
`test_page_preserves_required_low_frequency_causes_in_rank_order` places inline
assembly, unimplemented opcode and dependency-not-compiled below twenty other
causes. Page selection retains those rows in their original cause-rank order;
the compressed summary retains every cause and its idiom/diagnostic breakdown.
This is a report control, not a claim about new compiler or verifier outcomes.

Compare the count of a normalized error with its split rows. If one cause dominates only after summing many idiom combinations, fix the report first.

## Related lessons

[zero gain probes](zero-gain-probes.md), [idiom census before patches](idiom-census-before-patches.md), [barrier dependency closure](barrier-dependency-closure.md).
