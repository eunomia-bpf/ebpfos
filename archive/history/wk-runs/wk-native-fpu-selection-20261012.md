# Original native FPU ownership selection

Raw: `results/wk-native-fpu-selection-20261012/`. [CSV extract](wk-native-fpu-selection-20261012.csv).

P’s pushed [FPU handoff/CSV](../../../experiments/p-asm-files/native-fpu-boundaries-20261012.md) supplies six original source interfaces with matching selected canonical/L1 BTF signatures. Four state-save/restore boundaries are already declared. WK adds the original `kernel_fpu_begin_mask`/`kernel_fpu_end` ownership pair to [Entries](../../native-set.md): **174 functions total**, within the 200-function target. No function body or prototype is invented; registration remains SC work.

This host readback joins those six names to the last completed `results/wk-20261012T115821Z/` per-function table and the pushed [BusyBox coverage/CSV](wk-busybox-coverage-20261012.md). Save, begin, restore and end block **843 / 842 / 841 / 841** historical BusyBox roots respectively; counts overlap and are not projected gains. Five bodies do not compile due to recorded assembly/recovery requirements. `kernel_fpu_end` compiles but its own body is **not checked**, because `__local_bh_enable_ip` cannot be resolved in the prepared load. It is not a measured verifier rejection. The CSV retains actual compiler diagnostics, source prototypes and P’s context contracts for all six.

The pair must preserve the original same-CPU IRQ/preemption context, no-nesting requirements, fpregs locking and ownership release. Task-state boundaries retain configured xstate extent, alternatives, fixups and XFD updates. Independent supervisor APIs retain their initialized buffer, dynamic extent and independent mask requirements; their static BTF prefix sizes do not prove allocation extent.

No new compiler or KVM run, KOperation, registration or admission accompanies this declaration. Calls become satisfied dependencies only after actual prototype-checked imports are emitted and admitted with the matching L1 image. Whole-image and BusyBox counts remain unchanged; the active full wave predates native lowering. Compressed selection raw retires only after this analysis and CSV are pushed.
