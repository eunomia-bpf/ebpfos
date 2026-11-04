# Explicit CPU-instance update/query closure, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**The complete original `arch_set_cpu_capacity` and
`arch_scale_cpu_capacity` bodies are admitted together and run in KVM.**
Two separate four-vCPU guests compare 2,048 paired inputs and forty-word
states, with zero differences. Canonical stock admission retains both source
bodies and the test driver; M2's closure evidence join succeeds. The setter
is one new configured-image function, outside the BusyBox trace. The query
was already counted by the [read-only pilot](TYPE-CLOSURE-PERCPU-CAPACITY.md).

Source pin: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, Clang 18.1.3.
The saved IR and raw BTF are the same inputs as the read-only pilot:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea` and
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Both source bodies are leaves: no assembly, source callees or indirect sites.
The selected storage definitions are the pointer slot `arch_cpu_scale`,
the eight-entry `__per_cpu_offset`, and the original static-key object.
Their actual definitions, source initialization and accesses remain.

The pointer slot is ordinary `.bss`. Its source BTF pointee carries the
`percpu` tag and is the complete 16-byte `arch_hybrid_cpu_scale`, with capacity
at offset zero and frequency ratio at offset eight. The driver owns eight
whole objects and initializes both fields, the actual base pointer and
offsets `16*i`. It then calls the original setter followed by the original
query. Thus selected payload updates are constructed through a source export;
allocation and initial storage construction are still fixture operations.
No Linux storage is borrowed, no object is copied per component call, and no
native code implements either export in the eBPF execution.

Every input executes both source functions. Two fixture groups cover the low
and high halves of the 2,048 seed space, with 1,024 inputs each. These are
input groups, not independently substituted function tests. Each root is
called on all 2,048 inputs. All eight indices and both static-key alternatives
are exercised: 1,024 enabled updates and 1,024 source no-op updates.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-percpu-update-initial-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-percpu-update-initial-2d3e88d-20261007.tar.gz.md), [results/v-percpu-update-canonical-admission-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-percpu-update-canonical-admission-2d3e88d-20261007.tar.gz.md), [results/v-percpu-update-baseline-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-percpu-update-baseline-2d3e88d-20261007.tar.gz.md), [results/v-private-global-update-width-final-unit-20261007.tar.gz (record)](../../archive/history/data/v-private-global-update-width-final-unit-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-percpu-update).
