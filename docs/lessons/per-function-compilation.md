# Whole closures hid local compiler progress

Extracting and compiling every root’s whole call closure repeatedly makes one common callee block many roots before their own bodies can be measured.

## What happened

[8e61b2bb](https://github.com/eunomia-bpf/ebpfos/commit/8e61b2bb) changed the design to per-function units on 2026-10-04. The [999-cohort record](../history/m2-busybox-set-999-cohort.md) counts 671 assembly-blocked roots, only 53 blocked in their own bodies. The [U CLOSURE-CUT archive](../history/2026-10-10-u-imports-rounds.md) records the native-cut intermediate; [ce08e6a5](https://github.com/eunomia-bpf/ebpfos/commit/ce08e6a5) replaced that working loop with independent whole-image compilation and stock admission on 2026-10-07. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) requires real callee bodies for loading.

On 2026-10-10 a P scoped diagnostic mistakenly passed one inventory ID on stdin to `batch_units`. The tool ignores stdin: its default starts extracting every function. P stopped extraction at ID 5824, deleted the redundant units, and reran with `--select=19292`. No full compilation or load batch ran. Evidence: `results/p-btc-20261010/extract.log`, `extract-selected.log`, the [P measurement CSV](../../experiments/p-asm-files/btc-20261010.csv), and [`batch_units.cpp`](../../tools/componentizer/whole_kernel/batch_units.cpp)'s `Select` option. Check the real CLI before a scoped extraction; its `--select` list carries the scope.

## Root cause

Inference: duplicated closure extraction coupled local failure diagnosis to shared dependencies and inflated work. Replacing callees with native services exposed bodies but did not close the product graph.

## Options and trade-offs

Whole-closure compilation naturally includes real callees and enables inlining, but repeats shared work and masks local gradients. Per-function units support caching and generic cluster repair, at the cost of prototype/linking work and explicit closure accounting. BTF globals can verify independently; static helpers still depend on caller context. Grouping and later inlining preserve hot-call performance without asserting that every standalone admission is complete.

## Decision and rule location

[Design Compilation, P9 and Measurement](../design.md) specifies per-function units, component linking, own-body and closure-complete counts.

## Notice it early

Separate own-body stops from callee-only stops. Verify that every load contains actual callees and that closure-complete follows all edges.

## Related lessons

[native imports](native-imports.md), [global verification attribution](global-verification-attribution.md), [whole image course correction](whole-image-course-correction.md).
