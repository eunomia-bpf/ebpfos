# m2-unified-mc-round-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-mc-round-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 2,060,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The MC round at compiler source `b41c913a` finds **0/82** restored paths in
> both snapshots; raw `results/m2-unified-mc-round-20261005/{python-start,report/python}/`.
> The native/slot mode selection, guest-error reporting and compiler-entry
> report handoff in the inspected runtime updates remain orchestration:
> C++ emits the program contracts; Python records JSON and passes paths to the
> loader. No source/IR regular-expression generator reappeared in those updates,
> and no removed generator was restored, copied or called for this measurement.

Recorded command/input/tool observations:

- `m2-unified-mc-round-20261005/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler-mc/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/m2-unified/work/functions/3570/entry.bc -o /workspaces/repository/.build/m2-unified/work/functions/3570/entry-0.bc
- `m2-unified-mc-round-20261005/11626-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler-mc/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/m2-unified/work/functions/11626/entry.bc -o /workspaces/repository/.build/m2-unified/work/functions/11626/entry-0.bc
- `m2-unified-mc-round-20261005/14958-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler-mc/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/m2-unified/work/functions/14958/entry.bc -o /workspaces/repository/.build/m2-unified/work/functions/14958/entry-0.bc

Observed results (source statements, including failed attempts):

- `m2-unified-mc-round-20261005/3570-entry-0.log`: LLVM ERROR: scalar slot lowering: find_task_by_pid_ns: slot_result_not_u32_or_void
- `m2-unified-mc-round-20261005/11626-entry-0.log`: LLVM ERROR: scalar slot lowering: pcpu_block_update: slot_argument_not_scalar
- `m2-unified-mc-round-20261005/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler-mc/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/m2-unified/work/functions/3570/entry.bc -o /workspaces/repository/.build/m2-unified/work/functions/3570/entry-0.bc
- `m2-unified-mc-round-20261005/12042-entry.json`: vm_stat_account.arguments[0]=ptr
- `m2-unified-mc-round-20261005/2770-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler-mc/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/m2-unified/work/functions/2770/entry.bc -o /workspaces/repository/.build/m2-unified/work/functions/2770/entry-0.bc
- `m2-unified-mc-round-20261005/1346-entry-0.log`: LLVM ERROR: scalar slot lowering: save_fpregs_to_fpstate: slot_argument_not_scalar
- `m2-unified-mc-round-20261005/1346-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler-mc/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/m2-unified/work/functions/1346/entry.bc -o /workspaces/repository/.build/m2-unified/work/functions/1346/entry-0.bc

The extract contains 15,383 observation/field/table rows from 205 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,302 regular files and read 758 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-mc-round-20261005.tar.gz.001.csv](m2-unified-mc-round-20261005.tar.gz.001.csv), [m2-unified-mc-round-20261005.tar.gz.002.csv](m2-unified-mc-round-20261005.tar.gz.002.csv).
