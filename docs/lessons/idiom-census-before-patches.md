# Per-message fixes did not generalize Linux idioms

Fixing each new rejection with a bespoke pointer or loop rule can accumulate compiler exceptions without a coherent account of the underlying Linux idiom.

## What happened

[bc7f51ea](https://github.com/eunomia-bpf/ebpfos/commit/bc7f51ea) on 2026-10-01 introduced whole-program coverage; the [native-route idiom archive](../history/m2-busybox-native-route-measurements.md) records candidate detection and disagreements with first verifier failures. [Idiom README](../idioms/README.md) describes generic designs and proof scopes. [ce08e6a5](https://github.com/eunomia-bpf/ebpfos/commit/ce08e6a5) on 2026-10-07 then stopped new censuses as the working loop and required fixes to measured WK clusters.

The October 6 measurement defects have separate lessons: [unrelated nested fields](layout-presence-versus-access-path.md), [stored integer tags](stored-integer-tag-census.md), [assembly/global write destinations](assembly-write-destination-census.md), [missing reference families](reference-api-family-census.md), [inlined API effects](inlined-api-effect-census.md), [volatile-load summaries](volatile-load-effect-summary.md) and [value versus control dependence](value-flow-versus-control-dependence.md). Their corrections changed observed sets or fixture expectations while recorded KVM outcomes stayed unchanged.

On 2026-10-06, [ea693a21](https://github.com/eunomia-bpf/ebpfos/commit/ea693a21) replaced own-body/native-effect coverage bundles with full direct-closure idiom unions. Of 5,927 closed direct graphs, 2,670 had no detected idiom; none had an end-state admission proof. `calc_wheel_index` and `fast_mix` had empty candidate sets but older scalar-for-pointer failures; `chacha_permute` had an older store failure. Handling field-write candidates conditionally covered 518 further sets, and the next global-write/loop/per-CPU bundle 1,176; these were design requirements, not predicted admissions. Untyped stores, erased evidence, assembly, linking, entry/context types and recursion remained obligations. The 805 older name-projected load rejections included 339 structurally agreeing, 28 disagreeing and 438 ambiguous/unclassified diagnoses. The 92.4% figure used the 367 classified cases, not all rejections. Evidence: [the full October 6 census](https://github.com/eunomia-bpf/ebpfos/blob/b504d861/experiments/m2-busybox-set/IDIOMS.md), [ea693a21](https://github.com/eunomia-bpf/ebpfos/commit/ea693a21); raw `results/m2-closure-census-20261006.tar.gz`. This was read-only analysis with no new compilation or KVM run.

## Root cause

Inference: an error-message-shaped patch knew too little about producers, consumers and source semantics; a census corrected coverage but could become another detour if mistaken for compilation.

## Options and trade-offs

Per-case patches are fast locally but violate automatic P2 and risk semantic drift. An idiom census exposes recurring IR shapes and supports a sound generic lowering, with analysis effort and false positives. Measured failure clusters decide where to apply that work; a representative stock/differential control checks validity. Generic rules can improve many functions and preserve performance, but prevalence alone proves neither acceptance nor speed.

## Decision and rule location

[Design P2/P3](../design.md) keeps generic idiom designs; [implementation](../implementation.md) makes the whole-image cluster the priority and defers new censuses.

## Notice it early

Write the producer/consumer contract before patching a message, then compare candidate sites against actual first failures and expected gains. Include empty candidate sets and ambiguous diagnostics in the report; an empty set is an analysis observation, not a successful compile/load. [the full October 6 census](https://github.com/eunomia-bpf/ebpfos/blob/b504d861/experiments/m2-busybox-set/IDIOMS.md).

## Related lessons

[failure cause clustering](failure-cause-clustering.md), [typed memory model](typed-memory-model.md), [zero gain probes](zero-gain-probes.md).
