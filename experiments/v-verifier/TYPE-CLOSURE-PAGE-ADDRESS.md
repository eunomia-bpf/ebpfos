# Head-page tagged-mapping closure, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**`page_address_in_vma`: one new configured-image source function admitted
and running.** Two separate four-vCPU KVM guests compare **2,048 source
returns and forty-word states, zero differences**, including 36 successful
address results and 2,012 original `-EFAULT` results. Exact-object canonical
stock admission and M2's source/BTF/body/execution join both succeed.
All four program bodies survive. The function is outside the BusyBox trace;
this adds zero traced coverage.

This is a closed private head-page caller, not general decoded-pointer,
file-backed mapping, tail-page, RCU or MM-lifetime admission. The compiler
preserves all encoded field bytes and source decisions. No source body is
hand rewritten, verifier rule/limit changed, native dependency imported,
runtime validation added or broad rollout performed.

Pinned source Linux: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3.
Original IR SHA256:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Raw source BTF SHA256:
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The source closure is one complete original IR body, with no callees,
imported globals, assembly or indirect calls. Its saved configured-image
symbol is present; the changed shared ELF is neither used for type generation
nor re-pinned. The separate oracle compiles the original x86 body.

The eBPF driver constructs whole source-layout 256-byte folios and 192-byte
VMAs through libbpf C BTF declarations. Its two persistent 88-byte anonymous
objects are real test-owned data-map storage, with actual self-root pointer
identities. They are not native Linux objects or a fabricated nonzero scalar.
The selected source closure exposes no construction export. This fixture
establishes ordinary bounded lifetime for its own objects; unused Linux
reference, locking and allocation protocols are not exercised.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-page-address-base-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-page-address-base-2d3e88d-20261007.tar.gz.md), [results/v-page-address-canonical-admission-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-page-address-canonical-admission-2d3e88d-20261007.tar.gz.md), [results/v-page-address-type-controls-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-page-address-type-controls-2d3e88d-20261007.tar.gz.md), [results/v-private-argument-equality-copy-attrs-20261007.tar.gz (record)](../../archive/history/data/v-private-argument-equality-copy-attrs-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-page-address).
