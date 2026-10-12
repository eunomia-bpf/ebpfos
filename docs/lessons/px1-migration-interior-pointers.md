# Retaining field values does not retain pointers into relocated objects

The recorded failure or scope limit shows why retaining field values does not retain pointers into relocated objects.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

Scalar migration left 100,000 aliases updating the old storage. BTF-offset
translation of explicitly registered aliases redirected every update to the
new objects; its planning cost was 1.77 ms versus 4.06 ms scalar copying.
Evidence: `results/px1-interior-pointers-20261010a/console.log.gz`.

Aliases to removed or widened fields required rejection; failed preflight
kept every published alias intact. BTF supplied offsets, not the closed
alias registry. `docs/design.md` Components/data/versions and Safety own
migration correctness; field-value equality alone does not establish its
abstract-state or pointer-preservation obligation.

## Root cause

Scalar field copying left aliases referring to the old allocation.

## Options and trade-offs

Keeping objects in place avoids pointer rebasing but constrains layout changes. Registered alias translation enables a supported relocation with planning cost and more metadata effort; it cannot infer all escaped pointers. Unknown/removed selectors must refuse. P4/P5 requires complete holders and abstract-state preservation, beyond native private-object tests.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

After migration, update through every registered alias and observe which allocation changed.

## Compiler-derived caller-local destinations, 2026-10-12

The [real parser relocation prototype](../../experiments/proto/continuation-local-output-relocation/analysis.md)
keeps a child destination as a constant address relative to its current checked
caller record. All 750 correct comparisons match separate native Linux while
277 records move between live slots. A bounded negative destination stays in
the old slot: it also verifies, but 132 child stores overwrite the marked
retired local word and 54 caller loads/outputs become wrong. Source return
values and read streams still match. Moving only after the child returns
misses this live-destination failure; zero-valued/error calls can hide it in
the final output too. Full retired-slot checks expose those cases.

This uses compiler-derived addresses for two fixed local objects, not a closed
registry of all escaping aliases or reclaimed memory. The controller copies
400 bytes once between two slots of one map; both slots remain allocated.
All 554 correct/negative moves have observed address delta 512. Stock work
limits remain unchanged. Four raw attempts and adjacent CSVs preserve setup,
observer rejections and actual execution. Copying field values and redirecting
a still-live destination remain separate obligations under the existing design.

## Object instance identity without relocation, 2026-10-12

The [two-call parser experiment](../../experiments/proto/continuation-interleaved-local-output/analysis.md)
uses fixed record addresses and still exposes wrong object identity. A shared
child destination causes 64 wrong outputs and 64 writes to the other caller's
local object. Six write an already-present value, so unchanged bytes cannot
establish the correct destination. The privileged diagnostic compares the
actual pointer with the selected call's expected object; all forms admit under
unchanged verifier limits. Correct forms preserve all 128 original comparisons.

Twenty-four wrong writes land while the other caller awaits its post-return
load, producing 24 additional first-call output failures. Sequential/reverse
schedules hide those failures. Two allocated records, source return equality
and memory bounds alone do not establish the call-to-object binding. All
25,000 entry checks and full source streams are retained in compressed raw;
this adds no pointer permission, alias registry or concurrency proof.

## Related lessons

[stale pointee layouts](stale-pointee-layouts.md), [source census authority](source-census-authority.md).
