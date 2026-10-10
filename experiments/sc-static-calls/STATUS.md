# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Pair static-call key and callback reads by source object | No per-rule credit | Not executed |
| Retain source input bounds and checked unit-increment write intervals | Pending WK | Not executed |
| Specialize immutable callback-array inputs using their native element contract | Pending WK | Not executed |
| Retain containing source records across identity pointer PHIs, including callback overlays | Pending WK | Not executed |
| Require native alternatives and source index bounds for indexed effects; empty intervals stay empty | Pending WK; correctness repair | Not executed |
| Retain code-storage effects through pointer merges and numeric address operations | Pending WK; correctness repair | Not executed |
| Keep local addresses confined through bounded read-only merges | Pending WK; two false writer effects removed | Not executed |

The shared updater's two local pointer-slot stores now have data-only effects:
their addresses merge with list addresses but have only bounded, noncapturing
readers. Foreign alternatives keep their unresolved domains. Writes, capture,
callback views, overruns and advancing cycles refuse the exclusion.

Focused comparisons: **two of 67 hub/update rows change**, both local stores
in `__static_call_update`; **804 core writer/pointer rows remain identical**.
APIC and clock stay open under the remaining update/memory effects, so this
repair predicts no immediate closure gain. [The ranking](PRIORITY.md) keeps
these hubs first. Compiler controls pass; acceptance and differential execution
remain outstanding. The earlier source-storage candidate was withheld.

Latest completed WK 212020: **2,829 own-body / 2,602 closure-complete**;
**2,168 indirect / 139 binding** barriers, no SC-owned admission losses.
Active WK 001808's full verdict is pending. Earlier compiler changes await WK
acceptance; no SC full run or KVM execution.

Raw: `results/sc-key-escape-20261010.tar.gz` (`key-delta.json`,
`stores-delta.json`, baseline/candidate focused rows, compiler-control logs,
`summary.json`, frozen sources). Earlier withheld candidate:
`results/sc-hub-key-domains-20261010.tar.gz`.
Ranking: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`).
Target verdicts: `results/sc-hub-verdicts-20261010.tar.gz`.
