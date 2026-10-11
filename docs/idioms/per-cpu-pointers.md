# Per-CPU pointers

Linux areas, layouts, template addresses and dynamic allocations stay put.
`this_cpu_off` is the relocation delta: an object address is its original
symbol (section base plus offset) plus that delta. Another CPU uses
`__per_cpu_offset[cpu]`; a DATASEC-wide pointer remains unsupported.

The compiler binds source symbols only to matching native `.data..percpu`
BTF VARs and complete storage layouts. Stock `BPF_PSEUDO_BTF_ID` supplies
`MEM_PERCPU`; `this_cpu_ptr` returns bounded struct `PTR_TO_BTF_ID` or
read-only scalar memory. L1 inlines selection as GS ADD. Explicit source
selection occurs at the original GS read; reused deltas remain unresolved.
Direct GS reads use width-specific single-instruction KOperations, proved by
stock selection plus the same field load. A proved two-address source index
retains its exact alternatives and chooses one GS read at the effect point.
Scalar slots (`preempt_count`,
`cpu_number`) remain scalars. The existing current-task typed producer emits
one GS MOV; arbitrary pointer-field reloads remain nullable under the
[generic memory rule](memory-model.md).

Writes use source field authority and typed-store checks. Immediate and
register GS MOVs use width-specific KOperations: stock selection and the
identical field store prove one native GS write. Register-store proofs retain
the actual input type in r6 across selection; the compiler declares this
scratch register clobbered. Register MOVs provide scratch/return bookkeeping.
Exact field footprints feed the ordinary write table.
GS INC/DEC/ADD/SUB use 32/64-bit single-instruction KOperations;
AND/OR/XOR use 8/16/32/64 bits. Both retain ZF/SF results and the same field
checks. Source boolean/select indices keep their
exact alternatives at the effect point. RMW write footprints carry no
stored-value or non-null fact. Other RMW/cmpxchg, scalar writes, remote and
allocated-object typing still need sound producers. No split GS store/RMW,
inserted NULL check, instance array or read-side promotion is adopted.
Selection is never cached across a source re-selection: retained pointers
keep their original CPU identity after migration. Switching preserves the
areas and Linux's exclusion/lifetime conditions; incompatible layouts require
quiescence and migration of all users.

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
