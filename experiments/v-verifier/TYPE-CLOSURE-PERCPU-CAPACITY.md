# Explicit CPU-instance capacity closure, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**`arch_scale_cpu_capacity`: one new admitted/running configured-image
source function, 2,048 paired cases and forty-word states, zero differences.**
It is the first scoped explicit-index per-CPU pilot.
The complete original source closure contains one body, three defined source
globals, no assembly, no callees and no indirect sites. The pilot uses whole
source-layout objects and an ordinary owned region, not a manufactured
`MEM_PERCPU` kind or imported Linux storage. Broad rollout remains stopped.

Source Linux is `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, Clang 18.1.3.
Original IR SHA256 is
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
saved source BTF SHA256 is
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The configured-image symbol exists, but the function is outside the canonical
1,012-function BusyBox trace: its traced admission gain is zero.

The source pointer slot `arch_cpu_scale` is ordinary `.bss` storage. Its
actual BTF chain is pointer → `percpu` TYPE_TAG → 16-byte
`arch_hybrid_cpu_scale`, with two unsigned-long fields, `capacity` and
`freq_ratio`. It is not a pointer-valued VAR in `.data..percpu`. The source's
eight-element offset table selects the pointee instance, not the pointer slot.

The eBPF and separate native drivers initialize eight whole BTF-generated
objects, both fields, all eight offset entries and the actual pointer slot.
Each offset is `i * sizeof(instance)`. The original source gets indices
0–7, the original key predicate's two alternatives, and varying full-width
capacity/frequency bit patterns; the live setter's numeric protocol is not
claimed by this query test. The key object also comes from source BTF.
The fixture uses actual closure-owned data-map storage; no Linux object is
borrowed and no unrelated integer is trusted as its address.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-percpu-capacity-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-percpu-capacity-2d3e88d-20261007.tar.gz.md), [results/v-percpu-capacity-canonical-admission-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-percpu-capacity-canonical-admission-2d3e88d-20261007.tar.gz.md), [results/v-percpu-capacity-baseline-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-percpu-capacity-baseline-2d3e88d-20261007.tar.gz.md), [results/v-private-global-facts-unit-20261007.tar.gz (record)](../../archive/history/data/v-private-global-facts-unit-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-percpu-capacity).
