# Remaining scheduler storage inputs

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain every incoming storage obligation; no further relaxation | 0; no product change | Two scoped LLVM checks preserve actual bodies; no KVM |

The ranked clock/APIC prerequisites still include `dequeue_entities`. Its
35 stores retain **12 data-only / 23 unresolved** classifications with all
three recorded callers. At store 233, `pick_next_entity` supplies a merge
with five leaves: two data pointers, NULL, and two tree-node pointers adjusted
by −16 bytes. The merged declaration cannot replace the latter three storage
proofs. LLVM 18.1.3 reports the actual call argument **not known nonzero**,
with **no nonnull parameter contract** and **NULL pointers defined** in this
source function. Its earlier field load therefore supplies no NULL exclusion.
No container-only candidate can clear this obligation.

WK `175901` retains **eight unassociated key updates / 19,538 unknown
writes**; APIC read has two candidate targets, clock read five, both open.
APIC read blocks **12,275** compiled roots in that compiler checkpoint;
admission/closure remain pending. Saved CORE/image ranks remain clock
**1,491 / 14,389**, APIC read **1,485 / 14,368**. No SC-owned loss in the
last completed WK table.

[Key CSV](core-merged-inputs-20261011.csv). Raw:
`results/sc-core-merged-inputs-20261011.tar.gz`. The leaf query is extracted
from the frozen `5d33eb703` query in
`results/sc-core-cpu-select-effects-20261011.tar.gz`; its canonical private
input results agree with the subsequent export repair. The separate NULL
contract query uses LLVM 18.1.3 directly. Canonical IR/BTF are read in place;
only the selected writer and its three callers are materialized. Existing
WK reports supply the binding readback; no whole-image run or fixture.
