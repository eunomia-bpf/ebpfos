# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Aggregate callback producers cover every containing storage view | 0 credited; next WK full run pending | KVM pending |

Records **19 complete NULL clears**, including CORE page diagnostics, and
**seven additional field copies**. Unknown scopes become proven producers:
**627 → 601**. Global unassigned effects: **24,294 → 24,271**.
Copies check both storage domains and byte positions; complete clears cover
all prototype overlays. Partial/nonzero clears and unsupported or overrunning
copies retain unknown effects.
The old pass missed containing callback fields in compiler controls; corrected
controls refuse those copies before publishing any producer.

Known functions, prototypes and dispatches survive. No nominal set closes:
**1,604 fields** open, **36 indirect calls lowered / 3,514 unresolved**,
**374 static bindings** open. The largest barrier remains clocksource.read:
**1,491 CORE / 14,389 image roots** ([priority](PRIORITY.md)).
WK 061904: **2,600 admitted / 2,415 closure-complete**;
**2,167 indirect failures / 136 unresolved bindings**. Its completed run and
active WK 091650 preparation predate this rule; acceptance remains pending.
Canonical LLVM verification, both compiler suites and merged build pass.
No execution claimed. Bounded-index narrowing was deferred: no CORE candidates.

Raw: `results/sc-bounded-write-effects-20261009.tar.gz`: `summary.json`,
`checks.json`, aggregate producer/reader deltas, `priority-projection.json`,
before/guarded reports, frozen sources, controls, compiler logs, `source.diff`
and deferred diagnostics. Baseline: `sc-containing-field-effects-20261009.tar.gz`.
Canonical inputs stay in place; raw outputs are compressed.
