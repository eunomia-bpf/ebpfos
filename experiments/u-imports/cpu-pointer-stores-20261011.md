# GS stores through typed template operands

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Constant-field GS immediate/register stores through loaded or formal template pointers; exact source writer and stored-value accounting | **0 canonical admissions. Four scoped originals now emit:** `ftrace_filter_pid_sched_switch_probe`, `ignore_task_cpu`, `event_filter_pid_sched_switch_probe_pre`, `ignore_task_cpu.8189`. Next containing WK run pending. | **2,048/2,048** separate-native records: both static and independently checked trusted formal pointers, all four widths, immediate sign extension, scalar values and neighboring fields. |

The C++ lowering uses the existing single-instruction GS store descriptors.
CPU selection and the write remain at the source instruction; no selected
address is cached across preemption or interrupts. Constant source GEPs retain
their root and displacement. Numeric casts, negative/dynamic offsets and
nonzero LLVM address spaces remain unresolved. The ordinary proof still
checks the actual pointer, field bounds, stored value and current function's
writer authority. No kernel change, budget increase or new annotation.

The field tool now retains pointer writes and literal NULL from these lowered
stores in its nullability table. It uses the actual write width, rather than
the widened scalar call operand; RMW amounts supply no new pointer value.
**18 host controls** include exact loaded/formal writer fields, typed pointer
transport, literal NULL and conservative effective nullability. **16 existing
global-store controls** also pass. There is no non-null promotion; annotation
count remains **1 total / 0 added**.

Two actual tracing preparations, retaining the real source callees, reach
KVM but stop before their bodies at `arg#0 reference type('UNKNOWN ') size
cannot be determined: -22`. The two `ignore_task_cpu` preparations expose a
separate GS read binding stop after linking callees. These are not admissions.
`__mod_zone_page_state` still stops at its dynamic byte index, and
`__srcu_read_unlock` still needs its source index bound.

The nine final KVM controls give **2 admits / 7 refusals**: untrusted/NULL/
scalar/already-selected template inputs, pointer values passed as scalars,
missing authority and authority belonging to another function all reject.
Only valid stores into the existing private per-CPU sample execute. Native
Linux runs separately from the identical source IR. LLVM is **18.1.3**;
canonical loads use fixture-free L1 **3fde97bea**, image `2cb639d4f871`;
execution uses the existing GS family carrier `3e165cbc282b` versus native
`b068d04e3e74`, four CPUs / 1 GiB. No image, BTF or canonical IR was copied.

Raw `results/u-cpu-pointer-stores-20261011/` retains compressed source,
commands, compiler logs and complete guests. The first harness reads across
BTF fields and rejects; exact-width reads correct it. A shared map then
rejects exclusive ownership, and userspace updates after successful load are
also refused. Each program now owns its own map and generates test inputs
inside that program. Native GS setup initially requests a negative delta;
a static template plus stack-backed private storage supplies a valid base.
All four failed attempts remain. The [2,102-row CSV](cpu-pointer-stores-20261011.csv)
extracts final controls, effects, source fields and identities. WK alone
measures full-image admission.
