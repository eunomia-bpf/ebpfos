# A resolved name was counted before its targets were followed

A graph change can reclassify an unavailable name as an unresolved binding without admitting any function or closing its actual dependencies.

## What happened

On 2026-10-07 [e9099476](https://github.com/eunomia-bpf/ebpfos/commit/e9099476) restored typed field targets. [M2 closure history](../history/m2-closure-measurement-rounds.md) records 4,945 of 4,998 unavailable-to-unresolved shifts returning to unavailable, leaving 53 shifts. Raw `results/m2-static-field-correction-20261007.tar.gz`; source denominator and admissions were unchanged. This corrected a graph claim, not a measured admission gain.

## Root cause

Inference: traversing the replacement binding stopped before its callbacks and unavailable bodies, so the apparent barrier removal omitted the next dependency layer.

## Options and trade-offs

Counting renamed barriers is quick but measures bookkeeping. A closed target graph costs analysis of stores, updates and registrations; it correctly exposes prototype, missing-body and indirect-call barriers. Conservative expansion can overcount candidates, so report uncertainty rather than silently omit edges. Design P3/P9 requires admission of the conjunction over actual closed dependencies; performance is unaffected by the correction itself.

## Decision and rule location

[Design Measurement](../design.md) defines closure-complete as the conjunction; [static/indirect binding rules](../design.md) require closed target sets.

## Notice it early

Recompute the complete transitive graph after resolving a node. Record reclassification separately from new codegen, named admission and closure-complete.

## Related lessons

[static call bindings](static-call-bindings.md), [indirect callx](indirect-callx.md), [failure cause clustering](failure-cause-clustering.md).
