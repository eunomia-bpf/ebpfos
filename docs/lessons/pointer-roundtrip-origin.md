# Address arithmetic equality did not create pointer authority

Recovering a pointer from integer arithmetic is sound only when it preserves an existing capability’s origin and every path obeys the same address representation.

## What happened

The 2026-10-07 [pointer-register state](../idioms/pointer-register-state.md), [guarded roundtrips](../idioms/guarded-integer-roundtrips.md) and [pointer identities](../idioms/pointer-identities.md) record complete-graph recovery and excluded truncation/mixed origins. Raw copy rejection: `results/p-asm-memory-roundtrips-20261007/bpf-verifier.log`. [Tagged-pointer design](../idioms/tagged-pointers.md) retains `page_address_in_vma` scalar/bitmask failures and scopes successful closed caller tag channels; no universal decoder is claimed.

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
