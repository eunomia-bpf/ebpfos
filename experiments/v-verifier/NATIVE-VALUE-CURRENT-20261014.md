# Scalar-record exports on the current checker

| Rule / group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Native scalar-record ABI; complete registration directives | 79 current ABI failures; 11 exports | 0; 16 import stops clear, 15 newly compile | 4,096 `in_group_p` export results match separate native Linux membership |

[Key CSV](NATIVE-VALUE-CURRENT-20261014.csv). Handoff: `.build/v-native-value-current-20261014/image-complete`, image `ac5d7d2dde96`, checker `215e4ffe8`, [definition](native-scalar-records-20261014.def). All 1,563 entries register; valid/invalid load controls return 0/−22. No kernel, budget or KOperation change.

The C++ merger preserves registration-only prototypes, aliases, flags and contracts. Compiler-only subsetting dropped six assembly prototypes and stopped the first relink before boot. Complete merging repairs that failure. Twenty-seven controls include contract-loss refusals and 8,192 host result/store comparisons. All 535 original definitions across eight modified modules and all 1,563 original prototype graphs agree. Eleven new C entries describe scalar registers and call unchanged native bodies.

**No outstanding V regression is recovered.** Fifteen candidate loads retain eleven missing bindings, one scalar access, two pointer-input stops and one pre-body load failure (zero processed instructions). Support preparation is incomplete; binding-stopped bodies remain unmeasured. Prior regressions still need typed producers/stack-record handling and bindings. WK acceptance remains pending.

Raw: `results/v-native-value-current-20261014/` retains compressed sources, commands, failed/successful links and KVM triplets. Compiler arms use identical retained plugins and matching images. The verified caller invokes the actual `in_group_p` export; native `fsgid`/`getgroups` supplies the separate membership oracle. Fresh initial-namespace guests have fsgid 0 and no supplementary groups; 4,096 records agree. Other credentials/namespaces and BusyBox execution are untested.
