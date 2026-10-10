# Union pointers and expired RCU pointers share a trust modifier

The 2026-10-10 typed-store control follows the approved lifetime boundary:
ordinary Linux objects rely on preserved source synchronization; verifier-owned
references and RCU scopes still impose checks. It admits ordinary loaded-pointer
insertion and live RCU publication, and rejects acquired-reference escape and
stores after actual release/unlock. [Matrix/CSV](../../experiments/u-imports/typed-store-modeled-lifetime-20261010.md).

The real canonical `__bpf_lru_node_move_to_free` nevertheless rejects at its
first pointer store (13 processed instructions). Its source `node->list.prev`
loads a `list_head *` through a multi-member union. Stock `btf_struct_walk`
marks union walks `PTR_UNTRUSTED`; actual RCU unlock also replaces `MEM_RCU`
with `PTR_UNTRUSTED`. The store diagnostic reports `stored value is untrusted
or expired` in both cases. Same bits and BTF pointee type do not distinguish
a legitimate active union arm from an expired scope. Raw
`results/u-modeled-store-20261010/` retains both exact traces/source patch.

Allowing that modifier indiscriminately would break the expired-RCU negative.
Rejecting it remains conservative and blocks the real writer. A source-derived
subobject view checked by stock global-call contracts is a possible compiler
route, **not tested here**; a union exception or read-trust waiver is not a fix.
The dynamic LRU `counts[]` offset and current-task/scalar CPU-slot rules are
separate unresolved issues. [Current decision](../idioms/memory-model.md).

The previous diagnostic added a stronger blanket same-allocation requirement
than [design.md](../design.md#verification) authorized. It blocked ordinary
publication without measuring the actual read-side gap. Follow the stated
modeled-lifetime boundary while reporting the general Linux lifetime assumption
explicitly; do not promote these finite controls to a general lifetime proof.
