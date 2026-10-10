# A successful callee was mistaken for the named root

A BPF load may contain many global functions, check some successfully and then reject another. Neither the load return code nor an aggregate success count identifies the named root’s verdict.

## What happened

[9a1fbcb4](https://github.com/eunomia-bpf/ebpfos/commit/9a1fbcb4), 2026-10-07, corrected WK to count only the named root. The [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) records canonical KVM control `results/wk-subprogram-controls-20261008/`: caller global admitted, real callee rejected scalar-to-pointer access, closure-complete withheld. Stock log level 1 could discard earlier success messages; level 2 retains named checks. Actual callee bodies remain required by BPF_PROG_LOAD.

## Root cause

The verifier’s global checks are prototype-based and independent, but loading still supplies a complete object. Inference: whole-load status was conflated with the individual function’s check.

## Options and trade-offs

Counting load success is simple and sufficient for that whole load, but loses independently admitted roots when later callees fail. Counting any success inflates roots. Named log attribution costs parsing and complete logs, preserves stock semantics, and fits the two-level design metric. Static functions still need caller-context evidence. None of these load metrics establishes execution or performance.

## Decision and rule location

[Design Measurement](../design.md) separates own-body and closure-complete; the [WK measurement protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) records named checks and actual load results.

## Notice it early

Match every reported admission to its Validating/success section by name. Keep rejected and not-yet-checked bodies distinct.

The emitted BTF name can differ between compiler snapshots and from the source name.
The initial controls in `results/v-register-results-20261010.tar.gz` and
`results/v-packed-tables-20261010.tar.gz` loaded but stopped before execution on a wrong expected name; the corrected separate-KVM runs are distinct evidence.

The twenty most frequent functions in the retained canonical native trace
produced seven objects but zero complete loads; all seven stopped at unresolved
real callees before verification (`results/proto-hot-twenty-admission-20261010/`).
Their JIT cycles remain unmeasured: emitted instruction counts do not establish
executable bodies or substitute for the missing performance comparison.

## Related lessons

[per function compilation](per-function-compilation.md), [pointer return globals](pointer-return-globals.md), [guest output attribution](guest-output-attribution.md).
