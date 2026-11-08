# Union pointers and expired RCU pointers share a trust modifier

An untrusted modifier can describe different reasons for withholding pointer authority. Accepting it to recover an active union subobject would also accept an expired RCU pointer unless the compiler provides a separately checked source view. The real writer and expiry negative expose this conflict in the [typed-store matrix](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md).

**Initial phase below; follow-up:** stock global-call checks validate a source-derived
zero-offset `list_head` argument from the original LRU node address. Wrong task/scalar
arguments reject. With generic constant field-index branches, the real LRU admits
and 64/64 effects match native IR. This resolves the tested union route without a
trust waiver, but a later NULL-destination admission stops the memory model.
[Follow-up analysis/CSV](../archive/experiments/u-imports/typed-store-source-views-20261010.md).

## What happened

The 2026-10-10 typed-store control follows the approved lifetime boundary:
ordinary Linux objects rely on preserved source synchronization; verifier-owned
references and RCU scopes still impose checks. It admits ordinary loaded-pointer
insertion and live RCU publication, and rejects acquired-reference escape and
stores after actual release/unlock. [Matrix/CSV](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md).

The real canonical `__bpf_lru_node_move_to_free` nevertheless rejects at its
first pointer store (13 processed instructions). Its source `node->list.prev`
loads a `list_head *` through a multi-member union. Stock `btf_struct_walk`
marks union walks `PTR_UNTRUSTED`; actual RCU unlock also replaces `MEM_RCU`
with `PTR_UNTRUSTED`. The store diagnostic reports `stored value is untrusted
or expired` in both cases. Same bits and BTF pointee type do not distinguish
a legitimate active union arm from an expired scope. Raw
`results/u-modeled-store-20261010/` retains both exact traces/source patch.

The [ad4b9007 publication](https://github.com/eunomia-bpf/ebpfos/commit/ad4b9007) records 41 KVM verdicts (14 admit, 27 reject) and one absent configured-field prerequisite. Two LRU load attempts describe the same rejected body, not two affected functions. Separate four-vCPU guests match 64 insertion topology/effect snapshots and 64 original `device_is_bound` outputs; the BPF insertion is a raw global implementing Linux's four-store expression. Native original LRU IR runs but has no BPF counterpart. Candidate Linux #2 uses base `39766d799`, the archived diagnostic, LLVM 18.1.3/pahole 1.31 and unchanged budgets. Per-CPU struct read/write admissions are load controls, not executions. [Identities and limits](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md).

## Root cause

Stock union walking and RCU expiry both leave `PTR_UNTRUSTED`. Matching pointer bits and pointee type cannot recover which source path established a live permitted subobject. The diagnostic correctly refuses that modifier, so repairing ordinary publication alone does not admit the union-derived real writer. This is the source/trace explanation in the [memory-model analysis](../history/idioms/memory-model.md), not an executed false admission or general object-lifetime proof.

## Options and trade-offs

Allowing that modifier indiscriminately would break the expired-RCU negative.
Rejecting it remains conservative and blocks the real writer. A source-derived
subobject view checked by stock global-call contracts is a possible compiler
route, **not tested here**; a union exception or read-trust waiver is not a fix.
The dynamic LRU `counts[]` offset and current-task/scalar CPU-slot rules are
separate unresolved issues. [Current decision](../history/idioms/memory-model.md).

The previous diagnostic added a stronger blanket same-allocation requirement
than [design.md](../../docs/design.md#verification) authorized. It blocked ordinary
publication without measuring the actual read-side gap. Follow the stated
modeled-lifetime boundary while reporting the general Linux lifetime assumption
explicitly; do not promote these finite controls to a general lifetime proof.

A source-derived subobject view would preserve Linux layout and let stock global-call checking validate a supported nominal pointer, but needs compiler/type analysis and must not turn expiry into authority. At this source cut it is proposed, not validated. A union-specific exception is easier but loses the required expiry distinction; changing storage to avoid the union changes the configured source layout. Conservatively retaining rejection costs admission progress while preserving stock read facts. No writer speed, real LRU execution or WK gain was measured. [Approved boundary and open route](../history/idioms/memory-model.md), [design P3/P4](../../docs/design.md).

## Decision and rule location

The [landing control](../archive/experiments/u-imports/typed-store-landing-20261010.md)
found a further lifetime-erasure path: after a source NULL test, a live
`MEM_RCU` task pointer could enter ordinary `task_struct.last_wakee`. KVM
admitted eleven instructions; the negative was never executed. A live scope
at the store does not extend the pointer's lifetime past that scope. Kernel
`094d11884` requires an RCU read contract on the destination field and retains
that contract through ordinary parent walks. The direct and walked negatives
reject at seven/nine instructions. The remaining matrix and 64/64 read and
insertion differentials pass with unchanged budgets. This repairs a generic
modeled-lifetime check, not a new field permission or a blanket trust waiver.

[Memory-model.md](../history/idioms/memory-model.md) owns the approved modeled-lifetime boundary and unresolved subobject typing. The temporary kernel patch was removed and retained under tests only; no kernel gitlink, function-specific exception, read-trust waiver or compiler rollout landed. [Published cleanup and scope](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md).

## Notice it early

Compare the actual rejected register state with both a valid union-subobject load and an expired-scope negative. Keep real writer admission distinct from raw insertion, read-only comparisons and native-only LRU outputs. A proposed source-view control must reject invalid global arguments and expired values as well as accepting its positive; this review executed no such control. [Actual matrix and proposed route](../history/idioms/memory-model.md).

## Related lessons

[Read-side field facts](typed-store-read-facts.md), [memory-model gap](typed-memory-model.md), [union embedding walks](union-embedding-type-walk.md), [obsolete prepared oracle](prepared-native-oracle.md).
