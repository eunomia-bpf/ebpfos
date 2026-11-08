# Unresolved update-key fields

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Record native field identities in unresolved key effects | 0; diagnostic only | Three source bodies LLVM-verified; printed instruction IR and all four existing update rows unchanged |

The four sites name `tracepoint.static_call_key` (offset 16, 310 known keys)
and `bpf_dispatcher.sc_key` (offset 1440, zero known keys). Every destination
retains `key_memory_flow`. APIC's unknown updates/writes remain obligations;
no target set closes. WK alone measures full-image admission and closure.

[Key CSV](update-key-fields-20261012.csv). Raw commands, frozen compiler
`1be01a247`, paired reports and two signal-9 reader failures:
`results/sc-update-key-fields-20261012T065532Z/`, retained as
`results/sc-update-key-fields-20261012T065532Z.tar.gz`. The compact sequential
retry passes with a shared LLVM slot tracker. The post-failure OOM counter
is cumulative and does not identify either process's cause. Canonical inputs
were read in place; no new fixture, full compiler run or KVM run.
