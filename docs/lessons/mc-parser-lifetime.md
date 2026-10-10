# MC expressions outlived their parser context

A lifter cannot retain pointers into an MCContext after the parser destroys that context, even when release builds appear to produce correct results.

## What happened

The 2026-10-06 [P PARSER-LIFETIME archive](../history/2026-10-10-p-planner-rounds.md#parser-lifetime-compiler-defect-and-correction) records ASan heap-use-after-free in `liftUserRead` at `MCExpr::getKind()`. The fix copies the call target while the parser observer is live. Eight accepted and twenty excluded forms, plus 400,000 native host comparisons, passed after repair. The report explicitly credits no new admission or matching-cohort KVM execution.

## Root cause

The retained MCSymbolRefExpr was owned by the destroyed parser context; this is the source-recorded cause, independent of output equivalence.

## Options and trade-offs

Keeping the context alive would retain more compiler memory and complicate ownership. Copying only needed symbol/addend information inside the live observer costs small implementation effort and avoids dangling references. Guessing a symbol later is unsafe and can alter calls. The repair preserves instruction semantics and stock inputs, fits P2/P4, and makes no runtime speed claim.

## Decision and rule location

[Design Compilation](../design.md) requires a correct C++ MC lifter; the parser-lifetime archive records the implementation ownership convention rather than adding repository policy.

## Notice it early

Run lifetime diagnostics on symbol-bearing paths. Treat successful value comparisons as separate from compiler memory validity.

## Related lessons

[explicit relocations](explicit-relocations.md), [exact text assembly](exact-text-assembly.md), [debug type recovery](debug-type-recovery.md).
