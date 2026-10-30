# Scale and current evidence

The current whole-image counts, cohort identities, failures, tiers and timings
live in [WK STATUS](../../experiments/wk-whole-kernel/STATUS.md), with its
[append-only run table](../../experiments/wk-whole-kernel/STATUS.csv).
This page deliberately does not copy changing census numbers.

Read independent-body admission, closure-complete admission and verified
execution at the original entry separately. Compiling or loading a program
does not establish execution. [Program tiers](staged-plan.md#program-tiers)
keep verified eBPF, trusted eBPF and native code separate. Component coverage
uses [component entry points](components.md#switch-points-and-coverage).

Changed-source and differential-contract results live in
[the change study](../../experiments/wk-change-study/analysis.md).
[Acceptance](../acceptance-pocs.md) identifies the current claim boundaries.

Whole-image compilation, verification and entry coverage are scale
constraints. Reuse unchanged compilation units and verdicts, increase work per
boot, use persistent or parallel guests within the memory rule, and retain
identical failure records instead of retrying them. The measurement command's compile and verify stage targets under six hours for
the full configuration and under two hours incrementally; MEASURE's report
states measured time rather than treating targets as achieved.
