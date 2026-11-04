# A writing review lacked its starting baseline

A final review cannot reliably detect what a rewrite removed if it has no record of the text at entry. A committed baseline can differ from the work that was actually handed to the review.

## What happened

The 2026-07-14 [meaning-preservation review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/bootstrap/step-0002-20260713T004618-0700/02-write-gate/iter-refine-writing-20260714T143346-0700/2026-07-14-round-11-meaning-preservation.md) records a missing entry-snapshot directory. It used git show HEAD:docs/paper/... and rounds 0–10 as a fallback, explicitly calling that weaker than an entry snapshot. The [outer audit](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/bootstrap/step-0002-20260713T004618-0700/outer-audit-20260714T154246-0700.md) retained this process risk. The later same-day [review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/bootstrap/step-0004-20260714T161834-0700/iter-refine-writing-20260714T162746-0700/round-11-meaning-preservation.md) did have its entry baseline and caught two substantive losses. Neither PDF compilation nor absence of undefined references established preservation of meaning.

## Root cause

The final comparison’s input was missing. Inference: recovering a multi-step review from its reports did not recover the exact uncommitted starting text.

## Options and trade-offs

Reusing HEAD is cheap and useful when it is the actual starting text, but cannot reveal differences already present at entry. Recording the small authored text or its actual diff costs little disk and makes lost obligations reviewable. Requiring copies of canonical IR, BTF or images would waste shared disk and is unnecessary for this defect. The review supports faithful documentation of Linux behavior; it neither changes stock admission nor measures performance. Today’s evidence rules require honest bounds on the comparison.

## Decision and rule location

The historical review disclosed its weaker fallback, and the next writing cycle used an entry baseline. [AGENTS.md Execution evidence and Rule hygiene](../../AGENTS.md) owns accurate evidence and its canonical locations. This historical process defect was repaired; no runtime snapshot or product provenance mechanism is required.

## Notice it early

Before a rewrite, identify the actual small text being compared. If its starting state is unavailable, state that limit instead of certifying an exact preservation result.
