# Compose checked native ABI exports

| Group / rule | Size | Newly compiled | Newly admitted | Differential |
|---|---:|---:|---|---|
| Replay V's existing packet/result exporters on current members | 17 interfaces /36 roots | 7 (1→8); no losses | WK pending | Existing V families:4,096 pairs each; no entry tests |

[Providers](native-adapter-compose-20261014.csv),
[all affected roots](native-adapter-compose-20261014-callers.csv),
[counts/identities](native-adapter-compose-20261014-summary.csv).
Leading WK181433Z entries block125 overlapping paths.993 original functions
in10 retained members compare unchanged; the prior P exports stay.
Owned4-CPU/1GiB KVM registers5,594 IDs/return0/script0. All5,577 prior and17
contributed full BTF graphs match. No caller load/admission or entry execution.
Caller pairs use frozen43ee06c3a and one borrowed source; no separate full run.

[V packet differential](../v-verifier/NATIVE-PERMUTED-PACKETS-20261014.md) and
[V result differential](../v-verifier/NATIVE-SCALAR-RESULTS-20261014.md) are reused.
WK image `.build/p-native-adapter-compose-20261014/image`, SHA`a7dcea679b9c56d8157b0bce611ca26fd21650a85da0a48903fed59b25339576`;
[definition](native-adapter-compose-20261014.def); capture retains old registrations.
P owns the unresolved-binding/ABI classes; SC keeps closed indirect target sets.
Compressed raw `results/p-native-adapter-compose-20261014/` retains replay,
original-body/BTF checks, registry KVM and36 compiler pairs. Interrupted checks
resume only missing rows. Canonical IR/BTF/images stay borrowed; raw remains.
