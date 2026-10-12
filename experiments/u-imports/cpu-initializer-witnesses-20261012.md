# Preserve initializer evidence without allocating copied state

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Data retained only for per-CPU initializer checks keeps its LLVM definition without emitting another allocation. | **0**. Real nofault-copy and its two required source functions now open and load BTF; verification stops before its body on an unsized first argument. Containing WK check pending. | Fresh **1,024/1,024** read-only GS records match separate native Linux across four CPUs; five packet guards stay intact. Execution object is byte-identical to the preceding control. |

Retaining `current_task`'s original initializer also retained `init_task` and
its initializer dependencies as emitted data. That unnecessary allocation
required the native `init_stack` extern and prevented libbpf open. The generic
rule uses LLVM `available_externally` linkage for initialized objects used
only as initializer evidence. It keeps every initializer and source declaration.
Debug declarations for non-emitted objects and their unused declaration-only
dependencies remain compiler metadata instead of orphan BTF variables.

An ordinary instruction, opaque escape, alias or explicit source retention
keeps the object and its complete initializer dependency graph live. A new
runtime use restores its original linkage and debug declaration. Unlifted
assembly prevents this optimization. No source instructions, pointer facts,
NULL/lifetime promises, write permissions or execution ordering change.

Thirteen source-use cases pass **134 assertions**, including cycles, weak and
external declarations, explicit retention, runtime users, restored uses and
opaque assembly. Eighteen GS-store cases and eight CPU-initializer accounting
cases also pass. Paired scalar, load-authority, write-site, pointer-authority
and nullability tables are byte-identical; every effective field stays nullable.

Focused KVM links the real `copy_from_kernel_nofault`,
`copy_from_kernel_nofault_allowed`, and the initializer's actual
`do_no_restart_syscall` target. Baseline fails open on `init_stack`. The rule
opens and loads BTF, then rejects its load entry:
`arg#0 reference type('UNKNOWN ') size cannot be determined: -22`,
**5 processed instructions**, **own body not checked**. No original is executed.
The pointer argument contract remains an independent obligation; zone dynamic
CPU storage and ring nullability remain open.

Raw **`results/u-cpu-witnesses-20261012/`**, [CSV](cpu-initializer-witnesses-20261012.csv):
compressed paired outputs, complete logs, frozen sources/products and separate
native/BPF execution. LLVM 18.1.3; matching fixture-free L1 `35c68d729`, image
`1d1d9af62b94`; limits unchanged. Initial counterexamples are retained: the
two-function recipe lacked the real initializer callback; linkage alone left
orphan BTF extern variables; debug deferral initially hid initializer facts
from a reader. The final form preserves those facts and emits no orphan
variables. Initial host namespace/declaration mistakes are retained separately.
No kernel change or whole-image batch. Annotations **+0 / 1 total**.
