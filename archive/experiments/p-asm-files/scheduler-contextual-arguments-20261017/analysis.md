# Private unsized arguments — compiler checkpoint

| Rule | Functions newly admitted / linked in place | Differential test |
|---|---|---|
| Private void/code-pointer formals retain actual caller context through local linkage | 0 / 0; KVM not run | 11 paired host controls; executable IR unchanged |

The source linker makes only non-entry, non-export BPF members with unsized source pointer formals local. Every reached call remains checked by the ordinary verifier with its actual caller state. Public entries/exports, native targets, sized record/byte/scalar formals and unavailable descriptions keep their prior linkage. No instructions, types, annotations, target sets or budgets change. This is a compiler-only checkpoint at the maintainer's request to commit current work before the cpu_util PoC. No admission or execution claim; scheduler linked in place gain0.

Raw build receipts, controls and complete frozen source/tools are in `results/p-sched-contextual-arguments-20261017/` (`inputs.zip`). [Controls](checks.csv), [build identities](builds.csv), [counts](counts.csv). Both frozen builds succeed. Actual source graph verification and publication remain pending; the cpu_util projection PoC now has priority. No new toolchain fact or lesson is inferred from these host checks.
