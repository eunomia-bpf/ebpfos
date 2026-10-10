# Address arithmetic equality did not create pointer authority

Recovering a pointer from integer arithmetic is sound only when it preserves an existing capability’s origin and every path obeys the same address representation.

## What happened

The 2026-10-07 [pointer-register state](../idioms/pointer-register-state.md), [guarded roundtrips](../idioms/guarded-integer-roundtrips.md) and [pointer identities](../idioms/pointer-identities.md) record complete-graph recovery and excluded truncation/mixed origins. Raw copy rejection: `results/p-asm-memory-roundtrips-20261007/bpf-verifier.log`. [Tagged-pointer design](../idioms/tagged-pointers.md) retains `page_address_in_vma` scalar/bitmask failures and scopes successful closed caller tag channels; no universal decoder is claimed.

An earlier source-description consumer had the same need to preserve exact address identity through joins. The [2026-10-06 alias report](../history/toolchain-before-end-state/v-native-read-trials/BTF-CONTAINER-ALIASES.md), [0332f676](https://github.com/eunomia-bpf/ebpfos/commit/0332f676), found `insert_vmap_area`'s enclosing view rooted at `%13` but its read rooted at the identical single-input LCSSA PHI. Canonicalization followed a PHI/select only when every arm had the same SSA root and constant offset; equal pointee types alone were insufficient. Nullable/different/unknown/narrowed/cyclic alternatives remained unresolved, and original joins and observations remained. One additional read changed the first member-bounds failure to a store-ending log, not an admission: full paired KVM stayed 790/22, zero fresh target admissions. Eleven host alias cases and 2,000 differential pairs supported the scoped analysis. Raw: `results/v-container-aliases-6531-20261006.tar.gz`. This preserved an existing descriptive view, not new pointer trust or allocation authority.

## Root cause

Inference: numeric equality alone could be mistaken for verifier capability preservation. A pointer load, numeric address or encoded tag may have a different lifetime/origin obligation.

## Options and trade-offs

Blind inttoptr or arena casts are cheap and do not prove authority. Recovering complete seed-rooted SSA preserves original address bits with proof/analysis effort; unknown loads and scalar arms remain excluded. Closed tag channels can preserve encoded observations but need caller target/lifetime proofs. These generic rules fit P3/P4 and can improve code quality; stock acceptance and actual native comparison still decide their usable scope.

## Decision and rule location

[Design Verification](../design.md) requires typed safe accesses; the linked idiom files specify supported origin graphs and exclusions.

## Notice it early

Follow every PHI/select arm and width-changing operation. Test numeric observations as well as dereferences, and reject missing seeds.

## Related lessons

[loaded pointer is scalar](loaded-pointer-is-scalar.md), [loop scalar range](loop-scalar-range.md), [allocation reference protocols](allocation-reference-protocols.md).
