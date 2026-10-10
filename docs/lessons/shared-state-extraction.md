# Making shared globals private let O2 erase their behavior

A per-function extractor can silently change Linux semantics by internalizing mutable globals. Optimization may then fold reads or delete writes whose observers were removed.

## What happened

The 2026-10-08 WK baseline limitation is recorded in the original index and the [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md). Its O2 regression checks that a shared read and write survive extraction; the repaired transport/state controls are `results/wk-transport-state-controls-20261008/`. The archive explicitly says the baseline delta includes this measurement repair as well as owner compiler changes.


The distinct 2026-10-10 extraction failure that retained a declaration without its storage definition is recorded in [extracted global definition](extracted-global-definition.md).

## Root cause

The extracted module no longer represented external observers of source state. Inference: ordinary dead-code elimination correctly optimized the wrong module semantics.

## Options and trade-offs

Private state makes fixtures compact and can improve generated code, but is invalid for externally mutable source objects. Retaining all image data preserves observers but costs memory and repeated parsing. Keeping reachable data with its actual initialization and external visibility gives compact units without invented immutability. It fits P4/P9, with genuine static readonly facts usable only when proved.

## Decision and rule location

[Design Data stays where it is and P4](../design.md) preserves original storage; [WK extraction protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) preserves mutable visibility.

## Notice it early

Compare pre/post-O2 loads and stores to shared globals. Include a separately updated observer in a diagnostic; a constant fixture cannot catch lost shared behavior.

## Related lessons

[per function compilation](per-function-compilation.md), [debug type recovery](debug-type-recovery.md), [source less admissions](source-less-admissions.md).
