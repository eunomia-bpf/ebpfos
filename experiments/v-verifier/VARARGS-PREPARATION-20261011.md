# Varargs before argument legalization

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Lower native varargs during preparation before wide-call inlining; retain binding interfaces. | Pending WK. Four device-registration callers now compile; SC callees remain blocked. | 8,192 separate native/eBPF KVM pairs, zero differences across six outputs; three globals independently safe, unchanged limits. |

WK `081925Z` reports `tty_init`, `vtconsole_class_init`, `vty_init` and `misc_register` in its argument-ABI cluster. Frozen scoped pairs retain actual bodies and the original export/address initializer. `device_add` and `kobject_put` still have SC compiler stops. Twenty memory-call controls, ten interface controls and eight scalar profiles pass. All four prior V repairs remain admitted in completed WK `052645Z`.

The existing generic control uses five aliased memory inputs and a variadic word. LLVM 18.1.3; separate native Linux #10/BPF Linux #108 KVM guests, four vCPUs; 158 processed instructions. Binding-only interface rewrites were repaired before final execution. Initial runner and patch-selection failures are retained separately; no Linux caller load is claimed.

[Key CSV](VARARGS-PREPARATION-20261011.csv), [paired hexadecimal outputs](VARARGS-PREPARATION-20261011.cases.csv). Raw `results/v-varargs-order-20261011/`, compressed as `results/v-varargs-order-20261011.tar.gz`, retains frozen compilers, scoped stages, controls, publication audit and complete guest/verifier logs. Canonical IR/BTF/images stayed in place; WK alone runs the whole image.
