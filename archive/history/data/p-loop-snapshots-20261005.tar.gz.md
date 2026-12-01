# p-loop-snapshots-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-snapshots-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 307,200 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/MULTIPLE.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/MULTIPLE.md):

> No per-root outcome changes. Raw
> `results/p-loop-exits-20261005/canonical/{build.tsv,summary.json,comparison.json}`;
> baseline `results/p-loop-snapshots-20261005/canonical/`. No matching full
> direct-entry guest is configured. The KVM fixture below adds **zero BusyBox
> substitutions**, and its admissions are not cohort admissions.

Recorded command/input/tool observations:

- `p-loop-snapshots-20261005/canonical/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/p-section-order/work/functions/3570/entry.bc -o /workspaces/repository/.build/p-section-order/work/functions/3570/entry-0.bc
- `p-loop-snapshots-20261005/canonical/11626-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/p-section-order/work/functions/11626/entry.bc -o /workspaces/repository/.build/p-section-order/work/functions/11626/entry-0.bc
- `p-loop-snapshots-20261005/canonical/14958-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/p-section-order/work/functions/14958/entry.bc -o /workspaces/repository/.build/p-section-order/work/functions/14958/entry-0.bc

Observed results (source statements, including failed attempts):

- `p-loop-snapshots-20261005/canonical/3570-entry-0.log`: LLVM ERROR: scalar slot lowering: find_task_by_pid_ns: slot_result_not_u32_or_void
- `p-loop-snapshots-20261005/canonical/11626-entry-0.log`: LLVM ERROR: scalar slot lowering: pcpu_block_update: slot_argument_not_scalar
- `p-loop-snapshots-20261005/native.log`: LOOP_STEPS_DIFFERENTIAL_PASS cases=1000 chunk=64 prelude=once
- `p-loop-snapshots-20261005/native.log`: LOOP_ENTRY_DIFFERENTIAL_PASS cases=1000 chunk=64 prelude=once
- `p-loop-snapshots-20261005/native.log`: LOOP_CFG_DIFFERENTIAL_PASS cases=1000 result=final-only exits=early-and-normal
- `p-loop-snapshots-20261005/source-inventory.tsv`: counts.reason.parse_error=2
- `p-loop-snapshots-20261005/source-inventory.tsv`: counts.reason.scalar_snapshot=6
- `p-loop-snapshots-20261005/source-inventory.tsv`: counts.reason.non_scalar_invariant=44

The extract contains 2,895 observation/field/table rows from 202 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,409 regular files and read 808 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-loop-snapshots-20261005.tar.gz.001.csv](p-loop-snapshots-20261005.tar.gz.001.csv).
