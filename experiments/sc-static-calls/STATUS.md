# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Pair static-call key and callback reads by source object | No per-rule credit | Not executed |
| Retain source input bounds and checked unit-increment write intervals | Pending WK | Not executed |
| Specialize immutable callback-array inputs using their native element contract | Pending WK | Not executed |
| Retain containing source records across identity pointer PHIs, including callback overlays | Pending next full WK run | Not executed |
| Attribute constant fields of variable-indexed record instances using every complete native storage alternative | Pending next full WK run | Not executed |
| Attribute indexed native array fields; treat zero-length member intervals as empty | Pending next full WK run | Not executed |

Focused comparison of **96 allocator/scheduler stores**: four allocator data
writes leave the globally unknown set (**11 → 7**); four already classified
data writes gain a complete record domain. Scheduler writes remain **19
unresolved**. Previous callback effects and **263 native pointer identities**
are preserved. Native/LLVM layouts match: the complete-span refusal came from
zero-length members incorrectly intersecting the write. Compiler controls pass for
empty members, callback overlays, code-address transport and unknown inputs;
nonempty accesses to zero-sized arrays remain refused. IR bounds checks remain.

APIC read (**8,923 compiled closures blocked**) and clock read (**8,918**)
remain open and first in [the ranking](PRIORITY.md). WK 212020: **2,829
own-body / 2,602 closure-complete**, no SC-owned admission losses.
SC barriers remain **2,168 indirect / 139 binding**. The recent three write-domain
rules postdate that compiler snapshot; next WK acceptance remains pending.
Focused checks of six core writers retain **68 unresolved stores**; the private
allocator prototype is intact, while NULL/container and encoded tree-link flows
remain open. No additional rule or admission credit; no SC full run.

Raw: `results/sc-array-member-effects-20261010.tar.gz`: `summary.json`,
`checks.json`, baseline/final focused C++ checks, frozen compiler sources and
compiler controls, `projection-only-comparison.json`, native layout/seed checks.
Previous indexed-record effects: `results/sc-record-instance-effects-20261010.tar.gz`.
Callback-array lowering:
`results/sc-private-callback-dependencies-20261009.tar.gz`.

Latest ranking and focused source checks: `results/sc-core-container-effects-20261010.tar.gz`
(`priority/summary.json`, `summary.json`, `checks.json`, frozen C++ sources).
