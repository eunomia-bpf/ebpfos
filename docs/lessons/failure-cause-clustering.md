# Crossing failure causes with idiom sets hid the largest cluster

Grouping each failure by both its cause and the entire idiom set makes one common problem appear as many small unrelated clusters.

## What happened

[45aaf968](https://github.com/eunomia-bpf/ebpfos/commit/45aaf968) fixes cause-first ranking; the starting lessons records roughly 4,800 unlifted-inline-assembly functions obscured by crossed sets. The [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) preserves normalized causes, raw diagnostic breakdowns and candidate idioms separately. [Idiom census history](../history/m2-busybox-native-route-measurements.md) documents candidate/first-failure disagreements.

A 2026-10-10 bounded WK checkpoint loaded three newly compiled roots, then its diagnostic publisher raised `KeyError: idiom_candidates`: raw compilation rows had not received the normal report enrichment. [Original failure log](../../results/wk-newly-compiled-stock-20261010/checkpoint.log.gz). Recovery reparsed the retained stock triplets and added actual candidate labels and the complete source graph before clustering. It repeated no KVM loads and independently matched the two reusable verdicts to the parent object keys; the saturated-log verdict stayed uncached. [Recovered rows/audit](../../results/wk-newly-compiled-stock-20261010/summary.json.gz). This report failure did not change the measured loads or turn missing own-body checks into rejections. The reporting helper now obtains absent idiom breakdown labels from the existing source census, preserves supplied annotations (including empty sets), and leaves input rows unchanged. Removing those labels from the retained three-root table reproduces the original input shape; the repaired helper produces the exact published cause/diagnostic/idiom table with zero new stock loads. [Replay evidence](../../results/wk-newly-compiled-stock-20261010/raw-row-cluster-control.json.gz).

WK 001808 retained aggregate call-lowering diagnostics but did not request
the C++ passes' static/field binding reports. SC consequently had to consult
older target-set reports to explain its leading hubs. The normal preparation
now saves both reports as cache outputs and compressed run evidence. Output
paths also appear as normalized report environment settings in the cache
recipe: adding output files alone would not distinguish an old IR-only
record. A host control seeds that old record, requires one recomputation,
then restores byte-identical report contents under a different build path
without another invocation. Eight orchestration checks pass; no compiler or
KVM run. [Analysis and CSV](../../experiments/sc-static-calls/STATUS.md);
raw `results/sc-wk-binding-reports-20261010.tar.gz` (`controls.log`, tested
`run.py` and `test_cache.py`).

## Root cause

Inference: a source pattern annotation was used as part of the causal key although the actual first failure already identified a common compiler barrier.

## Options and trade-offs

Crossed sets support exploratory breakdowns but explode category count and obscure expected gain. Cause-first ranking is cheap, stable and directs effort at a generic compiler rule; retaining idiom breakdowns preserves source context without claiming causal proof. Over-normalizing can merge distinct causes, so original messages remain necessary. No runtime performance changes follow from report regrouping; the fit is P9’s failure-cluster loop.

## Decision and rule location

[Implementation Current phase](../implementation.md) ranks largest clusters; [WK report protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) defines normalized causes.

## Notice it early

Compare the count of a normalized error with its split rows. If one cause dominates only after summing many idiom combinations, fix the report first.

## Related lessons

[zero gain probes](zero-gain-probes.md), [idiom census before patches](idiom-census-before-patches.md), [barrier dependency closure](barrier-dependency-closure.md).
