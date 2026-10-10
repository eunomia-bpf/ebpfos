# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Pair static-call key and callback reads by source object | No per-rule credit | Not executed |
| Retain source input bounds and checked unit-increment write intervals | Pending WK | Not executed |
| Specialize immutable callback-array inputs using their native element contract | Pending WK | Not executed |
| Retain containing source records across identity pointer PHIs, including callback overlays | Pending WK | Not executed |
| Require native alternatives and source index bounds for indexed effects; empty intervals stay empty | Pending WK; correctness repair | Not executed |
| Retain code-storage effects through pointer merges and numeric address operations | Pending WK; correctness repair | Not executed |
| Candidate: separate complete source storage effects from callable prototype identity | Withheld; no gain demonstrated | Not executed |

Candidate checks: all **804 core writer/pointer rows** and **67 APIC, clock,
static-update and tracepoint-registration rows** are identical to baseline.
An isolated compiler control applies the storage description without recovering
pointer/call identity; changed pointer kinds, fragments and declarations after
access remain unusable. The candidate was removed from product code because
it does not repair the ranked barriers.

APIC and clock remain first in [the ranking](PRIORITY.md). The shared static-call
updater's `key.func` write already has a field destination; its temporary/list
pointer merges remain unresolved. Public `bpf_dispatcher_change_prog` has no
recorded IR callers, so its key inputs stay unknown. No target set closure or
stock admission is demonstrated by these checks.

Latest completed WK 212020: **2,829 own-body / 2,602 closure-complete**;
**2,168 indirect / 139 binding** barriers, no SC-owned admission losses.
Active WK 001808's full verdict is pending. Earlier compiler changes await WK
acceptance; no SC full run or KVM execution.

Raw: `results/sc-hub-key-domains-20261010.tar.gz` (`summary.json`, `checks.json`,
`keys.jsonl`, `candidate-keys.jsonl`, baseline/candidate stores and schema
controls, frozen sources). Earlier correctness repair:
`results/sc-integer-address-erasure-20261010.tar.gz`;
source-index effects: `results/sc-array-index-effects-20261010.tar.gz`.
Ranking: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`).
Target verdicts: `results/sc-hub-verdicts-20261010.tar.gz`.
