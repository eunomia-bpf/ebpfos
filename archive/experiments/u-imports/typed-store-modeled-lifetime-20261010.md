# Typed stores — modeled lifetime boundary

**Initial phase only.** The [follow-up](typed-store-source-views-20261010.md) admits and executes the real LRU writer, then finds an admitted NULL destination; rollout is stopped. This report retains its original 41 attempts.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Ordinary borrowed-object publication follows preserved Linux discipline; verifier-owned references and RCU scopes retain their checks | **0 WK gain; diagnostic only.** 41 KVM load verdicts: 14 admit, 27 reject; one configured-field prerequisite untested. Required wrong-value, authority, expired-reference/RCU and invalid-global-argument cases reject. | **64/64 loaded-pointer insertion topology/effect snapshots match**, separate four-vCPU native/candidate guests. **64/64 original `device_is_bound` outputs match.** Real LRU still rejects; no BPF LRU execution or model acceptance. |

The prior diagnostic required same-allocation ownership for **every** publication,
exceeding [design.md's approved boundary](../../../docs/design.md#verification):
ordinary Linux lifetimes are not generally proven. The corrected diagnostic
checks modeled lifetimes, exact BTF pointee/interior offset, address space,
read-side nullability/trust and the active global function's field authority.
It still rejects acquired-reference escape followed by release. No read facts,
verifier budgets or source layouts change.

**Open problem:** the independently verified canonical
`__bpf_lru_node_move_to_free` loads `node->list.prev` through a multi-member
union. Stock BTF walking marks it `PTR_UNTRUSTED`; its first pointer store
rejects `stored value is untrusted or expired` at **13** processed instructions.
Expired RCU pointers carry that same modifier. Allowing it indiscriminately
would admit the required expired-RCU negative. No exception for this function,
read-trust waiver, alternate storage representation or compiler rollout lands.
The earlier destination-only diagnostic also exposed the subsequent dynamic
`counts[]` offset; this candidate stops earlier and does not retest that path.
Current-task slot dereference and scalar per-CPU writes remain unresolved;
per-CPU `rcu_data.cpu` read/write loads now admit, **not executed**.

[41-verdict/one-prerequisite CSV](typed-store-modeled-lifetime-20261010.csv),
[128 native writer snapshots, 64 BPF insertion snapshots](typed-store-effects-20261010.csv),
[64 read pairs](typed-store-read-differential-20261010.csv).
The verdict ledger includes two actual LRU load attempts; they are the same
rejected body, not two affected functions. Insertion is a raw BPF/global-BTF
control implementing Linux's four-store `__list_add` order; its native oracle
is that source expression, **not a newly admitted canonical function**.
The native guest additionally runs unchanged original canonical LRU IR on
private source-layout lists (both source node types, rotation positions, flags
and CPU values); none of those LRU outputs has a BPF counterpart. Topology
snapshots contain all fourteen list edges, both counts, rotation, node
CPU/type/ref/pending-free and return value, encoded as indices rather than
addresses. Padding is not compared. Other admitted globals are load controls.

Raw: `results/u-modeled-store-20261010.tar.gz` (compressed and byte-verified
after this analysis and the follow-up extracts were pushed;
[retirement CSV](typed-store-source-views-retirement-20261010.csv)). Candidate Linux **#2**, base `39766d799e0f`, SHA
`1fd938cf3f334496eba585e9918a6383bebf237c1473e46f178f8301d1d0872f`;
LLVM **18.1.3**, pahole **1.31**, canonical configuration plus diagnostic L1,
**unchanged limits**. Canonical native image SHA
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
`identity.json`, exact source patch/configuration, build/prepare/guest commands,
serial logs, full verifier logs and both initial/final summaries are retained.
IR/BTF/images are referenced in place, not copied into results. Only three
canonical functions are extracted. No U whole-image run.

The initial insertion comparison caught a **stale native executable** after
its initializer changed: 48/64 matched. Rebuilding the native driver on the
prepared retry yields 64/64 with the same candidate kernel; both runs remain
in raw. [Two-stage CSV](typed-store-oracle-rebuild-20261010.csv).
The temporary kernel patch is reversed with an exact check; P's concurrent
KOperation edits remain. [Reproducible diagnostic patch](../../tests/typed-pointer-stores/l1-modeled-lifetime-control.patch)
is retained only under tests. No kernel-submodule change or gitlink is committed.
