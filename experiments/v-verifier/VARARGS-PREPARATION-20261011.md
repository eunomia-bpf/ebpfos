# Varargs before argument legalization

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Lower supported native varargs during preparation, before wide-memory call inlining; retain binding interfaces. | Pending WK's next containing full run. Scoped `tty_init`, `vtconsole_class_init`, `vty_init` and `misc_register` now compile. | 8,192 separate native/eBPF KVM pairs, zero differences across six outputs; three globals independently safe, 158 processed instructions, unchanged limits. |

WK `081925Z` reports all four callers in its 59-function argument-ABI cluster. Frozen baseline/candidate pairs use their actual bodies and `device_create_with_groups`' real address initializer. The original variadic export remains; its direct-call clone is lowered while its body is available, then ordinarily inlined. Their remaining `device_add` and `kobject_put` dependencies still have SC-owned compiler stops in that checkpoint. Twenty memory-call controls, ten retained-interface controls and eight fixed-scalar profiles pass. A binding-only control initially exposed an interface rewrite; both preparation and late lowering now refuse it. All four earlier V regression repairs remain admitted in completed WK `052645Z`; no new Linux load or whole-image admission is claimed.

The existing generic memory control adds a variadic word after five aliased memory inputs. LLVM 18.1.3; separate native Linux #10 and BPF Linux #108 KVM guests, four vCPUs; 8,000 distinct results. The final compiler was executed after the binding repair. An initial runner invocation supplied a file instead of the canonical directory and stopped before KVM; its failure remains in raw evidence.

[Key CSV](VARARGS-PREPARATION-20261011.csv), [paired outputs in hexadecimal](VARARGS-PREPARATION-20261011.cases.csv). Raw `results/v-varargs-order-20261011/`, compressed as `results/v-varargs-order-20261011.tar.gz`, retains frozen compilers, scoped inputs/stages, controls and complete guest/verifier logs. Canonical IR/BTF/images stayed in place; WK remains the sole whole-image batch.
