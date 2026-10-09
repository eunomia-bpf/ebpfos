# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Pair static-call key and callback reads by source object | No per-rule credit | Not executed |
| Retain source input bounds and checked unit-increment write intervals | Pending WK | Not executed |
| Specialize immutable callback-array inputs using their native element contract | Pending WK | Not executed |
| Retain containing source records across identity pointer PHIs, including callback overlays | Pending next full WK run | Not executed |
| Attribute constant fields of variable-indexed record instances using every complete native storage alternative | Pending next full WK run | Not executed |

Focused comparison of **96 allocator/scheduler stores**: nine allocator writes
leave the globally unknown write set (**20 → 11**): six data writes and three
`callback_head.func` writes. Scheduler writes remain **19 unresolved**. Previous
store effects and **263 native pointer identities** are preserved. Static/indirect
compiler controls pass, covering complete native alternatives, callback overlays, erased
code-address transport, wrong strides, extents and unknown inputs. This rule
classifies source writes; the original index and bounds checks remain in IR.

APIC read (**8,923 compiled closures blocked**) and clock read (**8,918**)
remain open and first in [the ranking](PRIORITY.md). WK 181325: **2,809
own-body / 2,584 closure-complete**, no SC-owned admission losses. Admission
and differential execution remain unmeasured for this rule; no SC full run.

Raw: `results/sc-record-instance-effects-20261010.tar.gz`: `summary.json`,
`checks.json`, baseline/final focused C++ checks, frozen compiler sources and
compiler controls. Previous identity-PHI effects:
`results/sc-container-source-anchors-20261009.tar.gz`. Callback-array lowering:
`results/sc-private-callback-dependencies-20261009.tar.gz`.
