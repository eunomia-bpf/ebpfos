# Per-message fixes did not generalize Linux idioms

Fixing each new rejection with a bespoke pointer or loop rule can accumulate compiler exceptions without a coherent account of the underlying Linux idiom.

## What happened

[bc7f51ea](https://github.com/eunomia-bpf/ebpfos/commit/bc7f51ea) on 2026-10-01 introduced whole-program coverage; the [native-route idiom archive](../history/m2-busybox-native-route-measurements.md) records candidate detection and disagreements with first verifier failures. [Idiom README](../idioms/README.md) describes generic designs and proof scopes. [ce08e6a5](https://github.com/eunomia-bpf/ebpfos/commit/ce08e6a5) on 2026-10-07 then stopped new censuses as the working loop and required fixes to measured WK clusters.

The [2026-10-06 census rounds](../history/m2-busybox-unified-rounds.md) caught several measurement mistakes before changing lowering: nested record layout overcounted unrelated fields; stored integer pointer tags lacked a `ptrtoint` ancestor; assembly memory outputs and scalar globals were omitted; reference API lists missed file, folio and namespace families; and native-callee labels missed inlined API scopes. A volatile-load fixture also wrongly expected `read_only` although LLVM's `mayWriteToMemory` conservatively returned `may_write`. Correcting the candidate sets changed conditional greedy rankings while every recorded KVM outcome stayed unchanged. The joins covered 1,008 of 1,012 current definitions using an older cohort; four roots remained unmeasured. Evidence: `results/m2-idiom-{census,pointer-flows,memory-outputs,reference-families,native-scopes}-20261006.tar.gz`, with exact per-round names in the linked record. These are separate census defects within this recurring problem, not new admissions or established ownership.

## Root cause

Inference: an error-message-shaped patch knew too little about producers, consumers and source semantics; a census corrected coverage but could become another detour if mistaken for compilation.

## Options and trade-offs

Per-case patches are fast locally but violate automatic P2 and risk semantic drift. An idiom census exposes recurring IR shapes and supports a sound generic lowering, with analysis effort and false positives. Measured failure clusters decide where to apply that work; a representative stock/differential control checks validity. Generic rules can improve many functions and preserve performance, but prevalence alone proves neither acceptance nor speed.

## Decision and rule location

[Design P2/P3](../design.md) keeps generic idiom designs; [implementation](../implementation.md) makes the whole-image cluster the priority and defers new censuses.

## Notice it early

Write the producer/consumer contract before patching a message, then compare candidate sites against actual first failures and expected gains.

## Related lessons

[failure cause clustering](failure-cause-clustering.md), [typed memory model](typed-memory-model.md), [zero gain probes](zero-gain-probes.md).
