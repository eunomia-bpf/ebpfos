# Function numbers belong to one prepared module

The recorded failure or scope limit shows why function numbers belong to one prepared module.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

Reusing an older WK inventory with a newer prepared module selected different
functions: `schedule` moved from 4330 to 4334. Evidence: invalid
`results/proto-core-verifier-size-20261010/` versus the name-checked
`results/proto-core-verifier-size-20261010-matched/`; the prototype now uses the
matching inventory and checks the extracted root name before compilation.
Trade-off: numbers make bounded extraction cheap, but only names checked against
the actual extracted IR prevent plausible counts and failures being attributed
to the wrong source function. This check catches an observed measurement bug.

## Root cause

WK caught the same trap in an unpublished ready-object checkpoint: an `id < 20965` filter selected 9,963 originals and 11 assembly auxiliaries, and 9,418 selected IDs named a different function in the previous prepared inventory. Existing early WK checkpoints and full-report comparisons already joined by source name; those results were unaffected. The ready checkpoint retains its initial request and [scope audit](../../results/wk-ready-stock-20261010/cohort-scope-control.json.gz), separates auxiliaries by canonical original names, and compares the same original-name cohort. `gradient_delta` now accepts a source-name scope; a regression swaps root/auxiliary IDs and excludes an unrelated prior admission. All 73 WK tests pass. The stock loads remain tied to their actual objects and reusable keys; their verdicts and whole-image timing are pending at this repair.

The numeric inventory described an older prepared module, so extraction selected another body.

## Options and trade-offs

Numeric ranges reduce parsing/memory effort but are meaningful only with the matching module. Checking the extracted source name catches the observed bug cheaply without a runtime provenance system. Wrong-root results must be excluded; actual stock verdicts and timings remain tied to the real body. This supports P4/P9.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Check the extracted root name before codegen and after changing preparation inputs.

## Related lessons

[measurement identity drift](measurement-identity-drift.md), [per function compilation](per-function-compilation.md).
