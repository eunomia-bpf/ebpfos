# TRAP dependency transport, 2026-10-12

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Emit exception records with each surviving terminal KOperation | None measured; WK pending. Extracted inline/file traps retain both handlers; removed traps retain neither. | Existing [UD2 family](terminal-trap-20261012.md): 16 native/L1 pairs, eight actual #UD pairs, zero differences. Instruction semantics unchanged. |

Module-level `llvm.compiler.used` did not survive WK unit extraction. It also
kept a handler record after optimization removed its only trap. The record
now belongs to the operation's MC emission. Ten dependency observations across
five paired controls cover extraction, file lifting and dead/plain exclusions.
All five paired BPF text sections are identical; six existing trap methods pass.

Identical-source `repair_env_string` and `BUG_func` retain 52/2 instructions,
identical executable sections and both handler dependencies. LLVM 18.1.3;
WK's recorded recipe and frozen non-P plugins. A fresh bounded KVM family load
on fixture-free Linux 7.1.8 #17, kernel `3efbed392`, admits eight instructions /
43 JIT bytes; `TEST_RUN` returns EPERM, with zero executed cases. Both compiler
arms are recorded in the [CSV](trap-record-transport-20261012.csv). The earlier
differential used native Linux exception entry; compiled hardware entry/return
and `handle_bug`'s saved-frame IRQ contract remain open.

No whole-image run. WK `082200` compilation has no losses and no completed
admission summary; its four inherited delay admission losses remain SC's
call-binding barrier. MSR recovery already emits. The first diagnostic manifest
used nonnumeric object IDs; the reader rejected it, and the corrected numeric
manifest succeeds without recompilation. Raw retains both attempts.

Raw: `results/p-trap-records-20261012/`, compressed after publication as
`results/p-trap-records-20261012.tar.gz`. No canonical assets copied; no owned
guest survives. A current source recheck confirms six U/V/SC controllers still
use raw `Popen` and leave guest init idling; the CSV names their committed
sources. These remain the other workstreams' launcher gaps identified by the
[shared guest audit](../p-inline-asm/guest-lifecycle-20261012.md).
