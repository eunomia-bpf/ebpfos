# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve storage declarations through nested acyclic merge paths | 0 credited; next WK full run pending | KVM pending |

Global unassigned effects: **23,871 → 23,744**. Resolves **127 effects** in
67 writers, including **13 in seven CORE functions**: scheduling, wait queues,
trees, allocation and ring buffers. No new global unknown effect or withdrawn
producer. Compiler controls catch callback overlays lost by the old flattening
walk, including declarations on intermediate merges. Recursive merges retain
the existing seed/leaf proof; NULL and overrunning spans remain unresolved.

Known functions, prototypes, calls and dispatches survive. No nominal set
closes: **1,604 fields** open, **36 indirect calls lowered / 3,514 unresolved**,
**374 static bindings** open. Leading barrier: clocksource.read,
**1,491 CORE / 14,389 image roots** ([priority](PRIORITY.md)).
WK 061904: **2,600 admitted / 2,415 closure-complete**; **2,167 indirect failures**.
That run and active WK 091650 preparation predate this rule.
Canonical LLVM verification, both compiler suites and merged build pass.
No execution claimed. Integer transport deferred: ten CORE candidates versus
12 for nested paths in the source-flow diagnostic.

Raw: `results/sc-merge-flow-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, effect/producer deltas, `priority-projection.json`, before/guarded
reports, frozen sources, compiler controls/logs, `probe-summary.json` and
`source.diff`. Baseline: `sc-guarded-pointer-effects-20261009.tar.gz`.
Canonical inputs stay in place; raw outputs are compressed.
