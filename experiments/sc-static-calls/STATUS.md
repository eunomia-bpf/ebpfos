# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain the native enclosing record for an exact first-member container | 0 credited; next WK full run pending | KVM pending |

Whole-image unknown writes: **23,158 → 22,771**. The compiler attributes
**395 effects in 166 functions** and retains **eight additional unknown effects**
when the enclosing source view exposes more storage. CORE accounts for
**17 removed effects**: `perf_event_sync_stat` (8), `prep_compound_page` (6),
`rwsem_mark_wake` (3). Native embedding and dominating source declarations
retain callback overlays; unrelated records and out-of-bounds spans remain refused.

Eight more callback fields and three additional targets are discovered.
No target set closes: **36 indirect calls lowered / 3,514 unresolved**;
all **374 static bindings** remain open. Leading [CORE priorities](PRIORITY.md)
and unresolved owner counts are unchanged. Latest completed WK:
**2,382 admitted / 2,228 closure-complete**; no gain attributed.

Both compiler suites, native-type controls, canonical LLVM verification and
merged compiler build pass; the extended controls fail on the baseline.
A mixed-generation dependency-plugin abort and initial control defects are
retained. These are compiler checks; no execution claimed.

Raw: `results/sc-source-domains-20261009.tar.gz`: `summary.json`, `checks.json`,
`compare.py`, before/guarded reports, removed/added effects, CORE membership,
frozen sources, controls, build/suite/pipeline logs and source diagnostics.
Baseline: previous fixed-dependency replay in
`results/sc-alternative-control-effects-20261009.tar.gz` (guarded reports).
Canonical inputs stay in place; expanded outputs removed.
