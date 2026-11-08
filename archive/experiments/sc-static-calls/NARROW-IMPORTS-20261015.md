# Narrow scalar imports retain the callee's checked entry

| Rule / group | Advanced; admitted; lost | Differential test |
| --- | --- | --- |
| Reconcile obsolete argument-extension promises; all12 affected scheduler callers among34 ABI-stop pairs | 12 joins; admission unmeasured;0 scoped losses | 12 pairs emit BPF; actual provider bodies unchanged;17 prior joins byte-identical |

A compiled BPF global already accepts unconstrained narrow scalar inputs and emits source-width normalization. Its matching import can drop an obsolete `signext`/`zeroext` input promise. Calls and their extension attributes stay unchanged; definitions gain no caller assumptions. Complete logical source types, widths, calling convention, packet ABI, result promises and every other register contract remain checked. Native kfunc imports, reverse/opposite promises and incompatible interfaces refuse. The rule applies at every compiled-unit join.

35 mechanism controls pass, including10,250 native host comparisons across1/8/16/32/63-bit signed/unsigned inputs. The ten control providers retain byte-identical BPF assembly bodies. Existing69 packet controls/3,096 host pairs,24 pointee comparisons and2,049 helper comparisons pass. Five other scheduler ABI pairs remain refused. These are LLVM/host/codegen checks, with no new KVM, original admission, execution or whole-module claim; WK owns acceptance.

[Counts](NARROW-IMPORTS-20261015-counts.csv), [all34 pairs](NARROW-IMPORTS-20261015-functions.csv), [controls](NARROW-IMPORTS-20261015-controls.csv), [identities](NARROW-IMPORTS-20261015-identities.csv). Compressed raw: `results/sc-argument-extensions-20261015/evidence.tar.gz`, including45 terminal units recovered through completed WK172810 cache recipes, both compiler arms,12 emitted objects and failed harness preparations. Canonical IR/BTF/images remain borrowed.
