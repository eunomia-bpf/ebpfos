# U — generic effect compiler rules

WK alone runs the whole image. Completed `020934Z`: **15,578 compiled /
2,545 own-body admitted / 2,398 closure-complete** of 20,965. Its 414
admission losses include **393 map-ownership losses**. Recovery and new-rule
credit require WK's next full run. No full batch launched by U.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| [GS arithmetic and exact write footprints](percpu-arithmetic-20261011.md) | **2 focused global admissions:** canonical `account_user_time` / `account_guest_time`; **WK gain pending**. 34 unique KVM controls pass (24 valid, 10 refusals). Kernel **e87ba7d05** pushed before gitlink. | **1,024/1,024** separate-native source records; wraparound, ZF/SF and neighboring bytes. |
| [Internal-map loader repair](map-ownership-20261011.md) | **3 focused recoveries:** unchanged complete `rdinit_setup`, `init_setup`, `rootwait_setup`. Original U regressions: 12/14 admitted in WK; two paired CPU-offset loads still reject after the map repair. 393 related losses screened, full recovery pending. | **1,024/1,024** private data/bss/rodata state records match separate native Linux. |
| [LOCK AND/OR byte/halfword and proof scratch repair](locked-bits-20261011.md) | **WK pending:** three canonical callers compile; standalone objects lack real callee bindings. 20 KVM controls pass (10 valid plus 2 stock diagnostic admissions, 8 refusals). Both scratch counterexamples repaired. | **1,024/1,024** instruction-family source effects match separate native Linux; global source independently checked. |
| [Original-layout CPU operations](percpu-symbols-20261011.md), [immediate](percpu-stores-20261011.md) / [register stores](percpu-register-stores-20261011.md) | Scoped RCU admission; newest GS store callers emit. Whole-image credit pending; kernel previously **545b245f4**, pushed before gitlink. | Current-task/source priority **5/5**; both store families **1,024/1,024** separate native records. |

Annotations **0**; no non-null promotion, instance arrays, raised budget or
inserted source checks. Scalar CPU writers, remaining GS RMW/cmpxchg, dynamic/remote/allocation
producers, phase/tagged-pointer proofs and the two historical CPU-offset
regressions remain open. All-eBPF boot/BusyBox untested.

[Whole-image verdicts](../wk-whole-kernel/STATUS.md),
[strict memory matrix](typed-store-landing-20261010.md),
[earlier lane history](../../docs/history/2026-10-11-u-imports-status-detail.md).
