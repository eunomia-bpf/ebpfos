| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Capture runtime-constant groups at their original boot patch point; bind exact MOV64/SHR32 immediate fields to those cells | **0** new admissions. WK confirms `_copy_from_user` compiles again; it now rejects nullable-pointer arithmetic. Scoped compilation: **36 instructions**. | **1,024 native/L1 KVM pairs**, zero differences or invariant failures; pure and shared-MC consumers, mutable-source changes, byte counts 255/256, full register results and carry. |

Final catalog: all **120** eligible bodies attempted, **46** lifted / **47**
aliases / **27** unavailable, five caller variants. Seven original init groups
capture, including `arch_cpu_finalize_init` → `USER_PTR_MAX`. Fifteen capture
controls and fifteen existing unbound-site controls pass. Missing, malformed,
conflicting or incompletely converted groups retain refusal. Pointer cells
retain their source type; no nonnull, lifetime or dereference authority is added.

L1 Linux 7.1.8 #28, native #19; **245** verifier instructions / **545** JIT
bytes. Original boot and user-memory faults were not executed. Copy input arms
share canonical origin, with different preparation; this is compilation
recovery, not an isolated admission delta. V owns user MOV/REP current-mm and
fault-prefix contracts; P continues SGDT. No kernel or WK runner change.

Initial recapture expectations failed identically in both guests because pure
asm results were reused; the corrected once-captured family passes. Failed
host builds, plugin registration, obsolete unit selection and recovered
first-source snapshots remain recorded. Guests were bounded, parent-owned
and powered off. Canonical assets stayed in place.

WK [containing scope/CSV](../../archive/history/wk-runs/wk-hubs-20261012T163236428240Z.md)
records +1 compiled / +0 own-body admitted / +0 closed on its matched hub
population. V continues the nullable-buffer contract.

Raw: `results/p-runtime-capture-20261012.tar.gz`; [key CSV](runtime-capture-20261012.csv).
