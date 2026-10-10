# A resolved name was counted before its targets were followed

A graph change can reclassify an unavailable name as an unresolved binding without admitting any function or closing its actual dependencies.

## What happened

On 2026-10-07 [e9099476](https://github.com/eunomia-bpf/ebpfos/commit/e9099476) restored typed field targets. [M2 closure history](../history/m2-closure-measurement-rounds.md) records 4,945 of 4,998 unavailable-to-unresolved shifts returning to unavailable, leaving 53 shifts. Raw `results/m2-static-field-correction-20261007.tar.gz`; source denominator and admissions were unchanged. This corrected a graph claim, not a measured admission gain.

On 2026-10-10, replay of WK 212020's seven observed APIC/clock target verdicts
found both APIC targets closure-complete, but only one of five clock targets.
The other clock targets retain assembly, callee or external-data barriers;
`read_hpet` has a compiled unit but its linked compilation still fails.
The 8,923/8,918 overlapping hub counts therefore supply priorities, not
predicted admissions. Both target sets remain open to unknown source effects.
Evidence: `results/sc-hub-verdicts-20261010.tar.gz`, `verdicts.json`, `hubs.json`
and `checks.json`; [SC priority](../../experiments/sc-static-calls/PRIORITY.md).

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

## Function values in used initializers also need compiled dependencies

On 2026-10-10, WK `132432` reported unavailable imports of already compiled
callback symbols in RCU, ftrace and firmware paths. The batch graph followed
calls but missed code references in the data those bodies used. A scoped C++
comparison recovers the reported reference in 31/34 roots, adds 222 edges and
removes none; indirect and assembly counts stay identical. Three remaining
firmware roots need the existing transitive callee walk. [Report and CSV](../../experiments/sc-static-calls/CODE-DEPENDENCIES-20261010.md);
raw `results/sc-code-dependencies-20261010.tar.gz`.

The shared [collector](../../tools/componentizer/component_link/code_dependencies.h)
follows actual instruction constants and referenced initializers. Its cycle
control checks both entries after caching the first one: memoizing an unfinished
recursive walk would lose a function reference on the second entry. Unused
retention lists and debug metadata are excluded. Recording an initializer
dependency does not close a mutable field, supply an unavailable body, or prove
its stock admission. Existing extractor controls pass; WK acceptance and KVM
differential execution remain pending.
