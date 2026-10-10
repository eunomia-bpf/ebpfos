# Address arithmetic equality did not create pointer authority

Recovering a pointer from integer arithmetic is sound only when it preserves an existing capability’s origin and every path obeys the same address representation.

## What happened

On 2026-09-24 the old memory-provider generator removed runtime alignment tests that converted its input pointers to integers. [099b1278](https://github.com/eunomia-bpf/ebpfos/commit/099b12786caf554eb89e1eb7e8d458069b81b302) replaced memcpy's paths with typed byte loads/stores; [c69c0500](https://github.com/eunomia-bpf/ebpfos/commit/c69c05003f50cbbc2132f4c199aa258ae768baf4) removed memset's 32-byte/word paths and its pointer-bit alignment test; [fd1d9de9](https://github.com/eunomia-bpf/ebpfos/commit/fd1d9de91756214649f99b32ef93a95d11ad51c5) made memmove's forward/backward loops bytewise while retaining its pointer comparison for direction. The stated compiler problem was lost BPF pointer provenance in a numerically ordinary alignment check. These inspected patches identify no new stock-verifier log or KVM admission result.

The memcpy commit adds a host byte/canary fixture covering eight source offsets, eight destination offsets and ten lengths, including zero; the memset fixture covers seven values, sixteen lengths and eight offsets. Those are 640 and 896 input combinations, respectively, calculated from the committed loops, not newly executed cases. Memmove adds source-shape assertions against ptrtoint. The emitted operations are unconditionally volatile despite accepting an `isvolatile` argument: these byte-result fixtures do not establish the full source ordering, fault or lifetime contract. [Memcpy fixture](https://github.com/eunomia-bpf/ebpfos/blob/099b12786caf554eb89e1eb7e8d458069b81b302/tests/target-upstream-jit-request/test_memcpy_semantic_boundaries.py), [memset fixture](https://github.com/eunomia-bpf/ebpfos/blob/c69c05003f50cbbc2132f4c199aa258ae768baf4/tests/target-upstream-jit-request/test_memset_semantic_boundaries.py), [memmove patch](https://github.com/eunomia-bpf/ebpfos/commit/fd1d9de91756214649f99b32ef93a95d11ad51c5).

The 2026-10-07 [pointer-register state](../idioms/pointer-register-state.md), [guarded roundtrips](../idioms/guarded-integer-roundtrips.md) and [pointer identities](../idioms/pointer-identities.md) record complete-graph recovery and excluded truncation/mixed origins. Raw copy rejection: `results/p-asm-memory-roundtrips-20261007/bpf-verifier.log`. [Tagged-pointer design](../idioms/tagged-pointers.md) retains `page_address_in_vma` scalar/bitmask failures and scopes successful closed caller tag channels; no universal decoder is claimed.

An earlier source-description consumer had the same need to preserve exact address identity through joins. The [2026-10-06 alias report](../history/toolchain-before-end-state/v-native-read-trials/BTF-CONTAINER-ALIASES.md), [0332f676](https://github.com/eunomia-bpf/ebpfos/commit/0332f676), found `insert_vmap_area`'s enclosing view rooted at `%13` but its read rooted at the identical single-input LCSSA PHI. Canonicalization followed a PHI/select only when every arm had the same SSA root and constant offset; equal pointee types alone were insufficient. Nullable/different/unknown/narrowed/cyclic alternatives remained unresolved, and original joins and observations remained. One additional read changed the first member-bounds failure to a store-ending log, not an admission: full paired KVM stayed 790/22, zero fresh target admissions. Eleven host alias cases and 2,000 differential pairs supported the scoped analysis. Raw: `results/v-container-aliases-6531-20261006.tar.gz`. This preserved an existing descriptive view, not new pointer trust or allocation authority.

## Root cause

The September provider source made integer address tests part of memory operations that still needed typed dereferences. Inference: numeric equality alone could be mistaken for verifier capability preservation. A pointer load, numeric address or encoded tag may have a different lifetime/origin obligation.

## Options and trade-offs

Blind inttoptr or arena casts are cheap and do not prove authority. Recovering complete seed-rooted SSA preserves original address bits with proof/analysis effort; unknown loads and scalar arms remain excluded. Closed tag channels can preserve encoded observations but need caller target/lifetime proofs. These generic rules fit P3/P4 and can improve code quality; stock acceptance and actual native comparison still decide their usable scope.

Typed byte operations avoid a runtime alignment test and simplify the scoped host byte checks, at the cost of more accesses than a valid wide-copy path; the September patches measure no performance difference. Using genuine static alignment facts can retain wide operations, but they must describe the real object and satisfy the backend and stock verifier. Dynamic loop bounds, memmove overlap behavior and source volatility remain separate obligations. The old Python IR-string generator is retired; today's C++ compiler must preserve those facts in generic lowering under [P3/P4](../design.md), without adding an arena cast or custom verifier. [Provider repairs](https://github.com/eunomia-bpf/ebpfos/commit/c69c05003f50cbbc2132f4c199aa258ae768baf4), [backend alignment lesson](bpf-memcpy-access-alignment.md).

## Decision and rule location

[Design Verification](../design.md) requires typed safe accesses; the linked idiom files specify supported origin graphs and exclusions. The September alignment shortcut was removed from the historical providers. **Open:** faithful memory-operation lowering and admission across the actual kernel closure; the host canaries do not close that work.

## Notice it early

Inspect alignment and overlap tests as well as the final dereference; an integer observation may already affect pointer classification. Exercise zero/tail/unaligned lengths and both overlap directions, keeping byte results separate from verifier acceptance. Follow every PHI/select arm and width-changing operation. Test numeric observations as well as dereferences, and reject missing seeds.

## Related lessons

[loaded pointer is scalar](loaded-pointer-is-scalar.md), [loop scalar range](loop-scalar-range.md), [allocation reference protocols](allocation-reference-protocols.md).
