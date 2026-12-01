# Function numbers belong to one prepared module

A numeric function ID identifies an entry in one prepared LLVM module, not a stable source function across preparations. Reusing IDs or an original-count threshold can select the wrong body, mix assembly auxiliaries into the original cohort, and corrupt comparisons even when each loaded object's verdict is valid.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

Reusing an older WK inventory with a newer prepared module selected different
functions: `schedule` moved from 4330 to 4334. Evidence: invalid
`results/proto-core-verifier-size-20261010/` versus the name-checked
`results/proto-core-verifier-size-20261010-matched/`; the prototype now uses the
matching inventory and checks the extracted root name before compilation.
Trade-off: numbers make bounded extraction cheap, but only names checked against
the actual extracted IR prevent plausible counts and failures being attributed
to the wrong source function. This check catches an observed measurement bug.

The later WK recurrence is recorded in [f495c54b](https://github.com/eunomia-bpf/ebpfos/commit/f495c54b), 2026-10-10, with the same source-name scope on both sides of the comparison. Its [frozen report](https://github.com/eunomia-bpf/ebpfos/blob/f495c54b/experiments/wk-whole-kernel/STATUS.md) records 7,305 reused verdicts and 2,669 queued new loads, not completed successes.

## Root cause

WK caught the same trap in an unpublished ready-object checkpoint: an `id < 20965` filter selected 9,963 originals and 11 assembly auxiliaries, and 9,418 selected IDs named a different function in the previous prepared inventory. Existing early WK checkpoints and full-report comparisons already joined by source name; those results were unaffected. The ready checkpoint retains its initial request and [scope audit](../../results/wk-ready-stock-20261010/cohort-scope-control.json.gz), separates auxiliaries by canonical original names, and compares the same original-name cohort. `gradient_delta` now accepts a source-name scope; a regression swaps root/auxiliary IDs and excludes an unrelated prior admission. All 73 WK tests pass. The stock loads remain tied to their actual objects and reusable keys; their verdicts and whole-image timing are pending at this repair.

The numeric inventory described an older prepared module, so extraction selected another body.

On 2026-10-10 [6f97305a](https://github.com/eunomia-bpf/ebpfos/commit/6f97305a), V reproduced the mismatch when selecting two tracepoint stubs from canonical
IR with prepared WK IDs: the second output was `pcpu_find_block_fit`.
Neither mistaken selection was compiled or loaded. Extraction by the two
actual function names supplied the final checks. The
[analysis/CSV](../../experiments/v-verifier/UNUSED-PROTOTYPES-20261010.md)
retains the excluded selection in `results/v-unused-prototype-20261010.tar.gz`.

The final [unused-pointer prototype control](unused-pointer-prototype-checks.md) uses actual source names. Neither mistakenly selected unit supplies compiler, admission or execution credit.

## Options and trade-offs

Numeric ranges reduce parsing/memory effort but are meaningful only with the matching module. Checking the extracted source name catches the observed bug cheaply without a runtime provenance system. Wrong-root results must be excluded; actual stock verdicts and timings remain tied to the real body. This supports P4/P9.

Joining the same source-name scope on both sides costs small report work and preserves valid individual verdicts. Recomputing a full run solely to repair the comparison would waste host resources; inventing successes for unmeasured selected roots would distort the gradient. No option changes Linux semantics, stock safety or compiled runtime performance.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Check the extracted root name before codegen and after changing preparation inputs.

## Related lessons

[Measurement identity drift](measurement-identity-drift.md), [per-function compilation](per-function-compilation.md), [partial cohort scope](partial-stock-cohort-scope.md), [module packet counts](module-packet-count-versus-frame.md).

## Joining two admitted-function tables, October 15

The [generic entry framework](../../experiments/rt-live/analysis.md) joined
scheduler and BusyBox verdicts but initially reused one run's numeric row IDs
as source artifact IDs in another. Five selected symbols were absent from the
unrelated unit; the idle and accumulation entries also moved by three IDs.
Join a saved, machine-generated source manifest by symbol, retaining its source
run, then apply the actual source/native prototype checks and fresh KVM load.
The corrected selection emits55 members instead of49 without function-specific
configuration. Both preparations and the final source/object byte comparison
remain in `results/rt-live-20261015-01/`. No whole-image batch follows from
this orchestration repair, and missing retired IR stays a separate stop.
