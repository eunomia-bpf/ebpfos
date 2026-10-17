# Source-derived native execution context

| Rule | Functions newly admitted / linked in place | Differential test |
| --- | --- | --- |
| Harvest configured source sleep/fault markers; propagate through actual native bodies and register stock `KF_SLEEPABLE` | 170 boundary contracts strengthened; new admissions 0. Scheduler linked in place **10 together**; one previously counted entry withheld | 4,096 native syscall/eBPF return-and-buffer pairs per image, zero differences; valid sleepable caller admits; non-sleepable and RCU-held callers now reject |

Clang18 captures markers that configuration removes from IR. Matching source scopes and native call edges carry the duty through existing ABI adapters. Image construction adds registration checks only: all8,518 IDs/prototypes/argument contracts and the native callee's machine code remain unchanged. The context-family JIT remains59 bytes; no new per-call timing study. [Contracts](native-contracts.csv), [admission controls](context-admission.csv), [differential](differential.csv), [13 host controls](host-controls.csv).

`put_timespec64` can fault/sleep, while the current replacement framework accepts only non-sleepable programs. Therefore `__x64_sys_sched_rr_get_interval` is withheld: this corrects the earlier11-entry count to10, rather than claiming lost0. The common ten-entry object loads twice, switches under standard BusyBox, and restores native through one journal, errors0. [Entries](entries.csv), [journal](journal.csv), [code readback](entry-code.csv). Individual body execution, including printers, is unobserved.

The linked-set census has21 distinct boundaries/33 static call sites; these are **not dynamic call frequencies**. Absence of a marker proves no context safety. Conditional sleep, locking/RCU annotations and reference ownership remain unenforced: [pending obligations](pending-obligations.csv), [boundary census](linked-boundaries.csv). This step enforces may-sleep and stock RCU exclusion only; complete shared-state/per-process safety remains open.

Raw: `results/p-native-context-20261017/` ([inventory](raw.csv), [identities](identities.csv), [counts](summary.csv)). Failed plugin lifetime, borrowed JSON text, registry string quoting, static library linking and three wrong program-context controls are retained; none receives execution credit. Borrowed native IR/BTF/images were not copied. Retired the older pushed image view:94,150,656 allocated bytes ([removals](prior-retirement.csv)); two image views remain. Raw is retired only after this analysis and its CSVs are pushed.

After 040bdcba4 and its analysis/CSVs were pushed, retired406429696 allocated bytes of owned build scratch and raw output. Kept the current ten-body checkpoint,one P root and two usable native image views;canonical inputs retained. [Retirement](retirement.csv).
