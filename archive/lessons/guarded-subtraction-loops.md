# A pure repeated-subtraction loop needed its arithmetic summary

A loop can compute a finite remainder and coupled increments without a stock-verifier proof of its source iteration count. Replacing it requires proving the arithmetic and all observable effects; a termination cap or discarded intermediate effect would change Linux.

The [clock regression repair](../archive/experiments/u-imports/clock-progress-20261012.md)
on 2026-10-12 distinguishes the original source-pure progress promise from a
tag left after effect lowering. The corrected zero-preserving summary rejects
`tk_xtime_add` at instruction34; its original two scalar loops contain no
observable iteration effects and carry the input LLVM loop progress promise.
Capturing that fact before lowering restores direct arithmetic and admission.
An original call prevents capture even when a later control erases the call;
unpromised and function-only controls retain their zero loops. No clock-field
range is inferred. An initial comparison used an older frozen plugin that
already erased zero and admitted; the corrected same-plugin/source comparison
is the recovery evidence, with separate-native whole-state coverage.

## What happened

On 2026-10-10 [b8dccdc7](https://github.com/eunomia-bpf/ebpfos/commit/b8dccdc7) added a generic C++ summary for pure, guarded unsigned subtraction loops. The canonical `tk_xtime_add` baseline rejected at instruction 38 with an infinite-loop diagnostic after 45 processed instructions. Summarizing its two loops changed its body from 57 to 54 instructions; the named global independently admitted after 75 processed instructions under unchanged stock limits. [Analysis and CSV](../archive/experiments/u-imports/subtraction-loops-20261010.md) cite `results/u-subtraction-loops-20261010.tar.gz`, including failed setup and saturated logs. LLVM 18.1.3 and canonical `2d3e88d9f` inputs were used in place; execution used existing L1 image #32, with native Linux separately. All 256 tested actual-body outputs match the complete 640-byte state and leave inputs unchanged. Four negative shapes remain LLVM-identical, and 4,096 defined host arithmetic comparisons match. Full-image gain and performance remain unmeasured.

## Root cause

The verifier retained an unknown subtraction recurrence rather than its quotient/remainder relationship. The [pass](../../tools/componentizer/idioms/subtraction_loops.h) requires a pure single-block loop, source entry proof `x >= divisor`, recurrence `x -= divisor`, and only final values escaping. Inference: arithmetic summarization exposes a fact that ordinary loop exploration did not recover here; the focused result does not establish that every subtraction loop needs this transformation.

## Options and trade-offs

Keeping the loop preserves source structure but leaves this stock rejection. A bounded cap can drop Linux work and is unacceptable. Runtime fallback conflicts with static admission and the end-state architecture. Computing remainder `x % divisor` and final increments `initial + (x / divisor) * step` preserves supported modular results with modest C++ analysis effort and division cost; no runtime timing was measured. Observable per-iteration operations and escaping intermediates exclude the summary. A zero divisor requires an actual nonzero proof or retention of its original nonterminating path. Saved progress metadata after source-operation lowering does not establish a source nonzero fact. Freezing selected SSA inputs at their definitions keeps the existing guard and division consistent for undef choices without changing defined behavior. These restrictions fit [Design P2–P4 and Compilation](../../docs/design.md); no verifier budget changes.

## Decision and rule location

[subtraction_loops.h](../../tools/componentizer/idioms/subtraction_loops.h), invoked by [the finite-effect pass](../../tools/componentizer/idioms/constant_loop_counts.cpp), owns the summary and exclusions. [Design Measurement](../../docs/design.md) and [Implementation Headline](../../docs/implementation.md) keep one scoped admission separate from WK's full-image delta. The execution wrapper's static-call context does not replace independent global admission.

## Notice it early

Inspect the source guard, final versus intermediate uses, divisor facts, modular accumulator width and effects before selecting arithmetic. Test zero/nonzero source promises and rejected shapes; compare the complete original-layout state separately from admission. Retain the initial log and actual load outcomes.

## Related lessons

[Loop API without a bound](loop-api-without-length-bound.md), [timed truncation](timed-loop-truncation.md), [scalar poison](scalar-select-branch-poison.md), [log capacity](px2-verifier-log-capacity.md), [source effect counts](store-event-versus-final-value.md).

## Mixed-width state and source zero behavior, 2026-10-11

The [division prototype](../../experiments/proto/archive/native-abi/division-recurrence-collapse/analysis.md)
selects WK's eight-slot `iter_div_u64_rem`, still rejected in report `020934`.
Its remaining dividend is u64 and its incrementing quotient is u32, so it
does not meet the existing summary's equal-PHI-type predicate. A C++ prototype
computes full u64 quotient/remainder for positive divisors and narrows only
the returned quotient. It keeps the original source loop for divisor zero,
rather than using the saved lowered loop's mustprogress metadata to erase
that path. The actual source header's empty read/write assembly statement
deliberately inhibits ordinary native modulo optimization.

Three completed canonical stock KVM guests retain eight load attempts and
77,952 native cases under `results/proto-division-recurrence-collapse-20261011/`;
thirteen adjacent CSVs contain the key data. The summarized static form
behind a positive-divisor caller admits at 20 processed instructions, two
states and 25 translated slots. It has no independent root success. The
original global, two mathematically bounded static callers and both
summarized globals reach 1,000,001 processed instructions. The positive
global caller does not remove zero from independent verification. In the
bounded caller trace, the divisor interval survives into the callee but the
dividend/divisor relation does not. Saturated diagnostics and compact retries
remain separate in the existing log-capacity lesson.

All 225,576 correct native comparisons and output canaries match. Source and
saved loops each run on 73,812 cases with quotient at most 4,096; 4,140 wider
cases check only summarized code against division/remainder. A deliberately
wrong native control derives the remainder after truncating the quotient and
fails 2,120 cases, including 2³² / 1. Nine zero-divisor children neither return
nor write their shared sentinel within a 100 ms watchdog window. The finite
window observes noncompletion; the unchanged source arithmetic establishes
nontermination at zero.

The reusable arithmetic is `return u32(N/D); *remainder=N%D` for positive D.
Keeping both integer widths costs explicit truncation and avoids losing high
quotient bits from the remainder. Keeping zero behavior preserves source but
leaves its verification problem. A checked all-caller nonzero fact or faithful
continuation still needs compiler work; this diagnostic caller supplies
neither an all-image fact nor WK gain. No product pass, verifier rule, BPF
execution or timing result is changed by the prototype.

## Fixed-width cursor recurrence, 2026-10-12

[Fixed-width windows/CSV](../../experiments/v-verifier/BUFFER-MOV-20261012.md) separates modular cursor conservation from unsigned remaining-count bounds at each access. LLVM spells guarded decrements as add-negative; both spellings need a no-underflow proof. A prior upper bound changed LVI’s cyclic range and lost the lower bound in the generic control. Reading the actual unsigned branch edge restores that fact without assuming a range. Three capped controls retain the positive eight-byte step while rejecting matching nine-byte underflow and a weak guard. Twenty-six cursor and twenty-nine numeric expectations pass; no verifier range, loop cap or termination fact is added.

## Generic mixed-width rule corrected, 2026-10-12

[Product repair and CSV](../archive/experiments/u-imports/mixed-subtraction-20261012.md)
now convert the full quotient separately to each accumulator's original width.
For an unproved divisor, a source-case split keeps the pure zero loop, emits
arithmetic only on the positive path and removes stale progress promises.
This corrects the existing rule as well as widening its counter support.
The initial width-only candidate's 19-instruction independent global admission
is withdrawn: finite positive comparisons did not discharge the recorded zero
counterexample. Preserve that raw outcome separately from semantic acceptance.

The final same-guest compact pair reports the original at 1,000,001 processed
instructions (E2BIG) and the preserved-zero global at 17 (infinite loop, EINVAL).
A test-only positive static caller admits at 34; all 1,026 actual-body records
match separate native Linux, including two real greater-than-2^32 subtraction
counts. Thirty-two finite forms, three excluded shapes and two zero/progress
controls pass, with 4,096 host records and both existing count suites.
No original admission gain, source guard, scalar argument annotation, kernel
change or budget increase is claimed; WK containing measurement remains pending.
The original all-caller nonzero/publication obligations remain separate.
