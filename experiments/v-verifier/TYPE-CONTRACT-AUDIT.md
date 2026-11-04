# Type producer contracts, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

This step refines the three open designs against the pinned source and stock
contracts: [per-CPU](../../docs/idioms/per-cpu-pointers.md),
[RCU](../../docs/idioms/rcu-protected-pointers.md) and
[user copies](../../docs/idioms/user-copies.md). **No new function is admitted
or running.** The audit selects smaller candidates and records the missing
CPU-context, lifetime and fault representations. There is no rollout,
native-object import, opaque service, source rewrite or verifier change.

Source: Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, original linked IR
SHA256 `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`,
saved raw BTF SHA256
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The replaced shared ELF and current kernel checkout do not supply these facts.

The initial `llvm-extract --recursive --func=...` projection discarded
global definitions. Its six storage errors were extraction artifacts:
`kernel_fpu_allowed`, `this_cpu_off`, `__preempt_count` and `vm_zone_stat`
are defined in the original module. That audit is superseded and retained
under `function-only-projection-summary.json`; it is not a source-closure
failure count.

The new read-only C++/LLVM/libbpf
[audit](type_contract_audit.cpp) traverses original instruction operands,
global initializers and aliases. It records used storage, exact BTF VAR/type
chains and DATASEC membership, source calls, indirect sites and original
inline/module assembly. It never changes IR or produces authority. Global
initializer references are included conservatively; address-referenced
functions are not necessarily dynamically reachable callees. Inline assembly
is recorded, not treated as decoded or closed.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-contract-repeat.json`, [results/v-type-contract-audit-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-type-contract-audit-2d3e88d-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-contract-audit).
