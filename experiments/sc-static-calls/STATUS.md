# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Fixed stack code-slot candidate: deferred; no canonical effect change | 0; compiler unchanged | Not executed |
| Non-overlapping bitfield candidate: deferred; no hub closed | 0; compiler unchanged | Not executed |
| Exact code transport retains every native slot alternative | 0 credited; next full WK pending | KVM pending |
| Unknown writes retain every matching native callback field | 0 credited; next full WK pending | KVM pending |
| All matching native SSA declarations constrain memory effects | 0 credited; next full WK pending | KVM pending |
| Native SysV varargs descriptor effects | 0 credited; next full WK pending | KVM pending |
| Complete PKRU register instruction effects | 0 credited; next full WK pending | KVM pending |

Unassigned effects: **22,705 → 22,666**: **39 resolved in seven writers**,
including SRCU initialization, IRQ work and per-CPU allocation; **zero CORE
member sites**. Exact code slots retain every native alternative, allowing
adjacent data effects to be distinguished. Unknown callback values stay on
their fields; partial/crossing intervals and incomplete declarations still
protect the whole object. Both compiler suites, canonical LLVM verification
and the merged build pass; the same control fails against the previous analysis.

All **1,608 field sets / 374 static bindings** remain open; **3,514 IR call
sites** remain unlowered. Nominal function targets, existing prototypes and
dispatches are unchanged; 274 object summaries retain additional uncertainty.
APIC read and `clocksource.read` remain the first hubs in [the ranking](PRIORITY.md).
WK 121314 predates this rule: **2,717 admitted / 2,520 closure-complete**;
no execution or admission increase attributed to SC.
WK's completed comparison reports 31 admission losses, owned by U/V;
none is assigned to SC.

The fixed stack code-slot candidate passes compiler controls and canonical
LLVM verification, but changes no target set, call, write or binding effect.
It stays out of the product. APIC read and clocksource read still lead the
ranking; their unresolved updates/writer effects remain the blocking work.
Candidate evidence: `results/sc-stack-code-transport-20261009.tar.gz`:
`decision.json`, `summary.json`, `checks.json`, `candidate.diff`, compiler
snapshots and raw logs. No WK admission or KVM execution credited.
The bitfield candidate also stays out: 22 unassigned writes become 18 data
writes and four scoped callback writes in device construction, with no CORE
member sites or closed sets. Both suites and canonical verification pass.
Evidence: `results/sc-bitfield-code-transport-20261009.tar.gz`, same files
plus binding-writer and object-effect comparisons.

Raw: `results/sc-code-transport-fields-20261009.tar.gz`: `summary.json`,
`checks.json`, effect deltas, before/guarded reports, compiler snapshots,
controls, `source.diff` and `regression-review.json`. Ranking and previous step:
`results/sc-ambiguous-write-domains-20261009.tar.gz`. Indexing stays deferred
(`results/sc-indexed-field-effects-20261009.tar.gz:decision.json`).
Canonical IR/BTF/images stay in place; raw outputs are compressed.
