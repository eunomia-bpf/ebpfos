# Per-CPU pointers

Linux per-CPU areas, layouts, template addresses and dynamic allocations stay
put. This CPU's typed base is the original `__per_cpu_start` plus the
`this_cpu_off` relocation delta, selected by one GS ADD KOperation. The
stock per-CPU helper/JIT already supplies that operation. A zero-storage
linker alias has a BTF struct containing the original DATASEC members with
unchanged types, offsets and extent. The DATASEC describes that area once;
listing overlapping alias and member allocations violates stock BTF rules.
No instance array, wrapper allocation or pointer-to-DATASEC is used.

Stock `BPF_PSEUDO_BTF_ID` types the area template as `MEM_PERCPU`;
`this_cpu_ptr` returns its bounded `PTR_TO_BTF_ID`. Variable access is base
plus the original section offset. Scalar variables remain scalar fields.
Pointer reloads remain nullable under the [memory rule](memory-model.md);
a source NULL condition is required before a nullable destination is used.
Another CPU's address is its original template plus `__per_cpu_offset[cpu]`;
stock remote selection remains nullable, so unchecked scalar-delta uses and
dynamically allocated per-CPU pointers still need sound producers.

Writes use the exact function's IR field authority and the generic typed-store
checks, including pointee, nullability and modeled lifetime. Bounds and
padding are checked; unknown or overlapping layouts grant nothing. Direct GS
reads/writes/RMW keep their original width, flags and single memory effect.
Selection occurs at the source instruction and is never cached across a
source re-selection. Retained pointers keep their original CPU identity after
migration. Switching preserves Linux's exclusion/lifetime discipline; changed
layouts require quiescence and migration of all users.

[Typed area control and CSVs](../../experiments/u-imports/percpu-area-20261011.md):
3 admits / 6 required rejects; 1,024 private-field effects match a separate
native Linux guest. No annotation or canonical admission is claimed.
Area metadata is opt-in until the compiler's original-symbol bindings and
write tables migrate together; WK retains its existing metadata meanwhile.

[Four-vCPU KVM control and CSVs](../../experiments/u-imports/percpu-symbols-20261011.md):
five valid admissions/six required refusals; canonical RCU global admits;
compiler-emitted current-task plus source `task_prio` matches five separate
native Linux priority cases. Annotation count **0**; WK gain pending.
[Earlier controls](../history/2026-10-10-per-cpu-pointers-before-typed-control.md).
[Immediate-store KVM/CSVs](../../experiments/u-imports/percpu-stores-20261011.md):
5 valid admissions / 10 refusals; 1,024 separate native record matches;
untouched canonical `rcu_momentary_eqs` emits, WK credit pending.

[Register-store KVM/CSVs](../../experiments/u-imports/percpu-register-stores-20261011.md):
6 admits / 12 refusals; 1,024 native record matches; untouched `cr4_init` emits,
WK credit pending. Annotation count remains **0**.

[Arithmetic KVM/CSVs](../../experiments/u-imports/percpu-arithmetic-20261011.md):
24 valid forms / 10 refusals; 1,024 separate-native records; two canonical
accounting globals admit. Annotation count **0**; WK gain pending.
[Logical effects and CSVs](../../experiments/u-imports/percpu-logical-20261011.md):
60 valid forms / 17 refusals; 1,024 native matches. Two timer bodies compile,
but unresolved callees prevent their complete load. Scalar writes remain open.
[Source-selected reads and CSVs](../../experiments/u-imports/percpu-read-choices-20261011.md):
1,024 native matches; both canonical clock bodies compile, then reject their
sequence retry loops. No new canonical admission or annotation is claimed.
