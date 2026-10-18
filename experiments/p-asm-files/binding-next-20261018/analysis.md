| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Apply the verified native binding mechanism to every newly touched WK caller | Paired compile/load and common entry replay pending; new credit 0 | Existing ABI mechanism unchanged; actual scoped replay follows |

Raw: `results/p-binding-next-20261018/`. The complete newly touched class through WK batch 0222 excludes the previous 2,479 replayed callers: 450 selected, 582 unchanged refusals. Same stronger-context image, WK compiler and exact relocated sources in both arms; only the selected compiler catalog changes. [Scope](scope.csv), [relocation](alignment.csv), [compile and verifier classes](phase-classes.csv), [counts](counts.csv), [inputs](identities.csv). This checkpoint is host preparation only. WK owns the sole full-image batch; no canonical image/IR/BTF copy or new timing study. Native caller-held lock/IRQ/RCU/per-CPU proofs and PoCs #2/#4 remain open.

[Prototype refusals](prototype-refusals.csv) retain actual optimized-away and promoted-argument cases. An undef debug location does not prove a missing native argument is zero or NULL. Initial orchestration selected an old retired build path and stopped before compilation; its corrected explicit root supplies this run. Raw diagnostic: `initial-orchestration.log.gz`.
