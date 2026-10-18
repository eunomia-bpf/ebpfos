| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Apply the verified native binding mechanism to every newly touched WK caller | Paired compile/load and common entry replay pending; new credit 0 | Existing ABI mechanism unchanged; actual scoped replay follows |

Raw: `results/p-binding-tail-20261018/`. The complete newly touched class through WK batch 0182 excludes the previous 1,178 replayed callers: 1301 selected, 509 unchanged refusals. Same stronger-context image, WK compiler and exact relocated sources in both arms; only the selected compiler catalog changes. [Scope](scope.csv), [relocation](alignment.csv), [compile and verifier classes](phase-classes.csv), [counts](counts.csv), [inputs](identities.csv). This checkpoint is host preparation only. WK owns the sole full-image batch; no canonical image/IR/BTF copy or new timing study. Native caller-held lock/IRQ/RCU/per-CPU proofs and PoCs #2/#4 remain open.
