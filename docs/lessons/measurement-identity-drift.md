# Different cohorts and recipes were compared as one compiler delta

Counts from different images, compiler recipes, root sets or workload windows cannot be treated as the effect of one lowering rule.

## What happened

The [999-cohort archive](../history/m2-busybox-set-999-cohort.md) explicitly says typed-dispatch 276/109 is not a delta against standard 260/101. [Canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) preserve concurrently landing pass changes. [Unified history](../history/m2-busybox-unified-rounds.md) records a same-count/same-kernel cohort collision; [native cohort history](../history/runtime-before-end-state/NATIVE-COHORT.md) distinguishes uncalled providers and scheduling variation from compiler regressions. Dates span 2026-10-03–06.

## Root cause

Inference: shared names and totals concealed changed experiment inputs. More observed calls can come from a different measurement window, not improved code.

## Options and trade-offs

Comparing newest totals is cheap but misleading. Frozen before/after input and one changed pass gives causal attribution at extra experiment cost. When multiple changes are unavoidable, report combined movement and new baseline honestly. Compact actual identities catch observed collisions without inventing runtime provenance gates. Design P4/P9 demands matching native source and meaningful image deltas; performance also needs comparable timing conditions.

## Decision and rule location

[Design Measurement](../design.md) requires a full rerun for canonical changes; [AGENTS.md](../../AGENTS.md) requires real compiler/verifier identities.

## Notice it early

Check denominators, actual compiler/pass recipe, image/BTF and workload scope before subtracting counts. Label projections and combined changes.

The SC indexed-erasure control initially froze C++ include dependencies but
omitted the LLVM-IR fixtures read by the Python test runner. The suite stopped
at missing `masked_store.ll`; this was an incomplete test snapshot, not a
compiler rejection. The corrected snapshot includes those fixtures and the
runner's other C++ controls. The first failure and completed replay are retained
in `results/sc-indexed-code-erasure-20261010.tar.gz`
(`indirect-controls-incomplete-inputs.log`, `indirect-controls.log`).

## Related lessons

[changed vmlinux](changed-vmlinux.md), [descriptor id drift](descriptor-id-drift.md), [performance attribution](performance-attribution.md).
