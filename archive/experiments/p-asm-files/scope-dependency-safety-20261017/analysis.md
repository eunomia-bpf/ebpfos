# Source boundary dependency checks

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Reject non-const builtins throughout inline scope dependencies | 0 originals; 2 unsound source-binding controls now refuse | 38 host controls;old inventories also retain original frame reads |
| Retained boundary family and scheduler object | 9 existing entries linked together; 0 new, 0 lost in this retained set | KVM: 12,288 native PID/reference comparisons, 0 differences; 11 invalid graphs refused; BusyBox/hotplug/rollback, 0 errors |

All 4 real stock mappings retain exact identities. Across 4 scheduler source units, the 61-body scope census retains 37 preemption disables/19 enables and 28 RCU locks/36 unlocks. Original-body admissions remain unmeasured. Final compiler output is byte-identical to the family object actually loaded in the guest; individual scheduler hits are unmeasured. No kernel, registration, verifier/budget change, timing study or whole-image batch. The L1 image inherits a 2048-subprogram cap versus upstream 256; print_dl_rq stays withheld.

A broader unevaluated-builtin refusal was withdrawn after it removed 2 real opening scopes. Clang marks builtin_constant_p const; its compilation-context dependence remains unresolved. This repair is a bounded restriction, not an arbitrary-C equivalence proof. Cross-call held context, hardirq/NMI and mutable-ops compatibility remain open.

Raw: `results/p-scope-dependency-safety-20261017/`; executed receipts: `kvm/scope-dependency-final/`. Compressed initial failures and withdrawn source controls are diagnostics, not extra admissions or execution. Adjacent CSVs retain counts, verdicts, scope identities and exact inputs. LLVM 18.1.3, KVM Linux 7.1.8 L1.

After `31547b62b8ee` and its analysis/CSVs were pushed, removed 50651136 allocated bytes of this step’s raw and scratch. Compressed source/guest replay, scope mappings and the checked family object remain in the single P build root; all 41 active thin members remain. [Retirement](retirement.csv).
