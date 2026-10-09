# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve native storage declarations on incoming PHI paths | 0 credited; next WK full run pending | KVM pending |

Global unassigned effects: **24,271 → 23,871**. Resolves **404 effects** in
184 writers, including **49 effects in 18 CORE functions**: scheduling,
wait queues, locking, allocation and tracepoints. Four previously ignored writes
regain global unknown effects; one callback write keeps its unknown value
on its native field. The old compiler missed that overlay in compiler controls.
Also recovers six complete NULL clears; no target or prototype is guessed.

Known functions, prototypes, calls and dispatches survive. No nominal set
closes: **1,604 fields** open, **36 indirect calls lowered / 3,514 unresolved**,
**374 static bindings** open. Leading barrier: clocksource.read,
**1,491 CORE / 14,389 image roots** ([priority](PRIORITY.md)).
WK 061904: **2,600 admitted / 2,415 closure-complete**; **2,167 indirect failures**.
That run and active WK 091650 preparation predate this rule.
Canonical LLVM verification, both compiler suites and merged build pass.
No execution claimed. NULL-only narrowing was deferred: one CORE candidate.

Raw: `results/sc-guarded-pointer-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, effect/producer deltas, `priority-projection.json`, before/guarded
reports, frozen sources, compiler controls/logs and `source.diff`.
Baseline: `sc-bounded-write-effects-20261009.tar.gz`.
Canonical inputs stay in place; raw outputs are compressed.
