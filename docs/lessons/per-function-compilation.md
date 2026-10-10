# Whole closures hid local compiler progress

Extracting and compiling every root’s whole call closure repeatedly makes one common callee block many roots before their own bodies can be measured.

## What happened

[8e61b2bb](https://github.com/eunomia-bpf/ebpfos/commit/8e61b2bb) changed the design to per-function units on 2026-10-04. The [999-cohort record](../history/m2-busybox-set-999-cohort.md) counts 671 assembly-blocked roots, only 53 blocked in their own bodies. The [U CLOSURE-CUT archive](../history/2026-10-10-u-imports-rounds.md) records the native-cut intermediate; [ce08e6a5](https://github.com/eunomia-bpf/ebpfos/commit/ce08e6a5) replaced that working loop with independent whole-image compilation and stock admission on 2026-10-07. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) requires real callee bodies for loading.

The distinct October 10 [scoped-selection mistake](scoped-unit-selection.md) started whole-image extraction because stdin did not select a function. Its retained partial and corrected selected runs concern invocation scope rather than a return to whole-closure compilation.

On 2026-10-06, [ea693a21](https://github.com/eunomia-bpf/ebpfos/commit/ea693a21) quantified the shared dependency problem: `_raw_spin_unlock` was reached by 695 historically rejected traced callers but had only 129 direct rejected callers; `_find_next_bit` was reached by 621 with only seven direct rejected callers and had no recorded helper admission. These ranks measured possible design reach, with zero confirmed callers unblocked. A caller still needed its own body, every other dependency, closed callbacks and component admission. Large root tables retained missing bodies and cyclic/dependent residuals rather than presenting a leaf fix as a complete kernel. Evidence: [the full October 6 census](https://github.com/eunomia-bpf/ebpfos/blob/b504d861/experiments/m2-busybox-set/IDIOMS.md), [ea693a21](https://github.com/eunomia-bpf/ebpfos/commit/ea693a21); raw `results/m2-closure-census-20261006.tar.gz`. This was read-only analysis with no new compilation or KVM run.

## Root cause

Inference: duplicated closure extraction coupled local failure diagnosis to shared dependencies and inflated work. Replacing callees with native services exposed bodies but did not close the product graph.

## Options and trade-offs

Whole-closure compilation naturally includes real callees and enables inlining, but repeats shared work and masks local gradients. Per-function units support caching and generic cluster repair, at the cost of prototype/linking work and explicit closure accounting. BTF globals can verify independently; static helpers still depend on caller context. Grouping and later inlining preserve hot-call performance without asserting that every standalone admission is complete.

## Decision and rule location

[Design Compilation, P9 and Measurement](../design.md) specifies per-function units, component linking, own-body and closure-complete counts.

## Notice it early

Separate own-body stops from callee-only stops. Verify that every load contains actual callees and that closure-complete follows all edges. Report direct callers, transitive callers and confirmed admission gains separately; overlapping dependency reach cannot be summed into a predicted gain. [the full October 6 census](https://github.com/eunomia-bpf/ebpfos/blob/b504d861/experiments/m2-busybox-set/IDIOMS.md).

## Related lessons

[native imports](native-imports.md), [global verification attribution](global-verification-attribution.md), [whole image course correction](whole-image-course-correction.md).
