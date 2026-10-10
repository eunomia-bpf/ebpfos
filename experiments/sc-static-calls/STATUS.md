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
remain open and first in [the ranking](PRIORITY.md). WK 181325: **2,809
own-body / 2,584 closure-complete**, no SC-owned admission losses. Admission
and differential execution remain unmeasured for this rule; no SC full run.

Raw: `results/sc-array-member-effects-20261010.tar.gz`: `summary.json`,
`checks.json`, baseline/final focused C++ checks, frozen compiler sources and
compiler controls, `projection-only-comparison.json`, native layout/seed checks.
Previous indexed-record effects: `results/sc-record-instance-effects-20261010.tar.gz`.
Callback-array lowering:
`results/sc-private-callback-dependencies-20261009.tar.gz`.
