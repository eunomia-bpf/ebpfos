# A partial run overwrote the complete result table

A diagnostic that completes only compilation can replace a table containing earlier load and execution outcomes. Finding a separate historical pass does not make the overwritten canonical report complete or current.

## What happened

On 2026-10-03 [4fa3ff25](https://github.com/eunomia-bpf/ebpfos/commit/4fa3ff25) records `run.py --package-only` rewriting `experiments/modules/batch/coverage.tsv` with the statuses it reached. The committed full-pass population weakened from 25 to 20 rows, while the coverage guard still passed using historical tables under `results/`. The repair required the admitted sources to have full-pass rows in the canonical table itself, with a negative control reporting `CANONICAL_WEAK`. [The archived differential STATUS](../history/toolchain-before-end-state/difftest/STATUS.md) retains that failure and the distinction between current claims and documentary old evidence. It does not establish that five source packages had regressed in the compiler or verifier.

## Root cause

The partial writer shared the complete report's destination, and the reader merged evidence from different runs without preserving the current claim's scope. The failure was loss of measurement state rather than evidence of a new execution result.

## Options and trade-offs

Overwriting a single convenient filename is cheap but loses later-stage evidence. Reusing old statuses without identifying their old inputs risks false current claims. Writing diagnostics separately, or preserving a clearly scoped complete report with explicit partial updates, costs modest report management and little disk compared with IR/images. A fresh full run can replace the canonical result after completion, at KVM/compiler cost. No report convention changes Linux fidelity, stock admission or runtime speed; it must accurately distinguish those stages under today's unified compiler.

## Decision and rule location

The historical guard exposed the weakened table. Current [Design measurement](../design.md) requires complete matching-input results for canonical changes; [AGENTS.md](../../AGENTS.md) prohibits claiming unexecuted experiments. This lesson does not reinstate retired native-package admission/provenance checks.

## Notice it early

Before publishing an output, compare its attempted stages and row population with the report it replaces. Keep compile-only, load and execution outcomes explicit; a partial rerun must not manufacture or erase a full-round claim.
