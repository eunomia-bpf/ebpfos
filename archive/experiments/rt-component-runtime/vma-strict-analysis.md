# VMA replacement on the newer generic checker

The VMA runtime now defaults to WK's published image containing generic checker
`215e4ffe8`. Both layout versions and the complete compiled runtime pass again
with **unchanged executable sections and publication contracts**. This is a
fresh admission and execution check of the existing component, with no compiler,
runtime C, verifier or budget relaxation.

The image is
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
read in place from `.build/wk-typed-store-20261014T092314Z/image`. WK's
[handoff](../../history/wk-runs/wk-native-checker-20261014T092314Z.md)
records its added generic scalar/NULL checks and positive/negative controls.
Earlier WK totals are explicitly historical until their containing recheck.
RT ran only this component and its preceding regression, never a whole-image
or 1,012-function batch.

Four fresh four-vCPU KVM guests run native original functions separately from
compiled execution. Each layout guest matches **152 requests, 760 direct source
calls, eight held calls, eight switches, 24 completed copies, eight cancellations,
eight partial-publication rollbacks, 125 expected refusals and zero failures**.
Each switching-only regression guest matches the preceding 144 requests,
720 direct calls, eight switches and eight rollbacks with zero failures.
The compiled guest uses the compiled C loader, entry ledger, quiescence,
migration and rollback; its source functions have no native fallback.

The full existing layout differential passes its 29 checks. The report also
compares all six normalized layout histories with the preceding image, all
three executable objects and both exact contracts. Together with the consumed
image check, **41 comparisons pass**. The byte-level graph model, partial-call
states, reference refusals, reverse defaults, cancellation with continued work,
and rollback checks remain those in the [layout analysis](vma-layout-analysis.md).
The report's output-directory option keeps historical CSVs intact. All43 full
extracts are retained compressed as `full-extracts.tar.gz` under the layout raw;
eight small committed CSVs carry the current results and comparisons.

Both component variants independently check all four originals at3050/3071
processed instructions,1147/1150 slots and19 function records. The complete
layout runtime still admits at156,782 processed instructions with limit1,000,000.
[Verifier evidence](vma-strict-verifier.csv) identifies every loaded version.
The source, objects, schemas and two frozen compiler recipes are retained in
the compressed work archives. Kernel changes are limited to the already
published newer generic checker; RT changed no kernel file or KOperation.

| Layout median transport measurement | Native | Compiled |
|---|---:|---:|
| Prepare replacement |29.378 ms|27.725 ms|
| Final copy |24.995 us|10.306 us|
| Publish entries, code and layout |22.015 us|8.930 us|
| Final drain/retry/copy/publication interval |336.345 us|404.813 us|
| Whole closed interval including injected failures |1.577 ms|1.952 ms|
| Close old program |96.950 us|89.457 us|
| Ordinary five-call request |17.870 us|2.800 us|

These are eight switch trials and128 ordinary requests, including the existing
test/control transport. Native ordinary samples span0.780–50.960 us; the
compiled samples span1.500–16.130 us. Scheduling and transport variation prevent
a speedup, direct-call overhead or zero-cost switching claim. Full ranges are
in [timings](vma-strict-timings.csv); unchanged instructions are established
separately from these measurements.

Raw `results/rt-vma-strict-20261014-01/` contains the fresh layout guests,
full extraction and comparisons against
`results/rt-vma-layout-20261014-05/`. Raw
`results/rt-vma-strict-regression-20261014-01/` contains the two fresh
switching-only guests, compared with `results/rt-vma-group-20261014-04/`.
Build commands, actual image/compiler readback, objects, verifier logs, serials,
requests and raw histories remain compressed. Canonical IR/BTF and images were
read in place. [Attempts](vma-strict-attempts.csv),
[results](vma-strict-results.csv), [comparisons](vma-strict-differential.csv),
[programs](vma-strict-programs.csv), [context](vma-strict-context.csv) and
[scope](vma-strict-scope.csv) complete the eight committed extracts.

Four private BusyBox-path originals are now rechecked under the newer checker.
The preceding total of twenty remains historical, with sixteen other originals
awaiting this recheck. This neither rejects those sixteen nor credits their
older loads under the newer checker. **Live Linux routes replaced remain zero**.
Linux object/alias discovery, live effects and locking, interrupt/sleeping
handover, complete layout users and physical retirement remain open. The
private graph and supplied two-entry ledger do not establish those obligations.

```sh
python3 archive/experiments/rt-component-runtime/run_vma.py --layout --out results/NEW-LAYOUT
python3 archive/experiments/rt-component-runtime/run_vma.py --out results/NEW-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_vma_strict.py \
  --run results/NEW-LAYOUT --regression results/NEW-REGRESSION
```
