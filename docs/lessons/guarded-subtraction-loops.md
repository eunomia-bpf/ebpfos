# A pure repeated-subtraction loop needed its arithmetic summary

A loop can compute a finite remainder and coupled increments without a stock-verifier proof of its source iteration count. Replacing it requires proving the arithmetic and all observable effects; a termination cap or discarded intermediate effect would change Linux.

## What happened

On 2026-10-10 [b8dccdc7](https://github.com/eunomia-bpf/ebpfos/commit/b8dccdc7) added a generic C++ summary for pure, guarded unsigned subtraction loops. The canonical `tk_xtime_add` baseline rejected at instruction 38 with an infinite-loop diagnostic after 45 processed instructions. Summarizing its two loops changed its body from 57 to 54 instructions; the named global independently admitted after 75 processed instructions under unchanged stock limits. [Analysis and CSV](../../experiments/u-imports/subtraction-loops-20261010.md) cite `results/u-subtraction-loops-20261010.tar.gz`, including failed setup and saturated logs. LLVM 18.1.3 and canonical `2d3e88d9f` inputs were used in place; execution used existing L1 image #32, with native Linux separately. All 256 tested actual-body outputs match the complete 640-byte state and leave inputs unchanged. Four negative shapes remain LLVM-identical, and 4,096 defined host arithmetic comparisons match. Full-image gain and performance remain unmeasured.

## Root cause

The verifier retained an unknown subtraction recurrence rather than its quotient/remainder relationship. The [pass](../../tools/componentizer/idioms/subtraction_loops.h) requires a pure single-block loop, source entry proof `x >= divisor`, recurrence `x -= divisor`, and only final values escaping. Inference: arithmetic summarization exposes a fact that ordinary loop exploration did not recover here; the focused result does not establish that every subtraction loop needs this transformation.

## Options and trade-offs

Keeping the loop preserves source structure but leaves this stock rejection. A bounded cap can drop Linux work and is unacceptable. Runtime fallback conflicts with static admission and the end-state architecture. Computing remainder `x % divisor` and final increments `initial + (x / divisor) * step` preserves supported modular results with modest C++ analysis effort and division cost; no runtime timing was measured. Observable per-iteration operations and escaping intermediates exclude the summary. A zero divisor requires a source mustprogress promise making infinite pure iteration undefined, or proof of nonzero. Freezing selected SSA inputs at their definitions keeps the existing guard and division consistent for undef choices without changing defined behavior. These restrictions fit [Design P2–P4 and Compilation](../design.md); no verifier budget changes.

## Decision and rule location

[subtraction_loops.h](../../tools/componentizer/idioms/subtraction_loops.h), invoked by [the finite-effect pass](../../tools/componentizer/idioms/constant_loop_counts.cpp), owns the summary and exclusions. [Design Measurement](../design.md) and [Implementation Headline](../implementation.md) keep one scoped admission separate from WK's full-image delta. The execution wrapper's static-call context does not replace independent global admission.

## Notice it early

Inspect the source guard, final versus intermediate uses, divisor facts, modular accumulator width and effects before selecting arithmetic. Test zero/nonzero source promises and rejected shapes; compare the complete original-layout state separately from admission. Retain the initial log and actual load outcomes.

## Related lessons

[Loop API without a bound](loop-api-without-length-bound.md), [timed truncation](timed-loop-truncation.md), [scalar poison](scalar-select-branch-poison.md), [log capacity](px2-verifier-log-capacity.md), [source effect counts](store-event-versus-final-value.md).
