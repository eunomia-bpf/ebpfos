# v-btf-unified-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-unified-20261005.tar.gz`. Run date 2026-10-05 (name); workstream V; stored allocation 66,813,952 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw compiler/source snapshots, cut inputs, recipes, regressions, all three
> object sets, audit, comparisons and guest output:
> `results/v-btf-unified-20261005.tar.gz`. Disposable work is removed after
> archiving. The original 30 form repairs remain IR-origin fixes; this round's
> additional repair retains load metadata at its IR origin.

Recorded command/input/tool observations:

- `v-btf-unified-20261005/types-only/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-btf-unified/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/v-btf-unified/work/functions/3570/entry.bc -o /workspaces/repository/.build/v-btf-unified/work/functions/3570/entry-0.bc
- `v-btf-unified-20261005/types-only/11626-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-btf-unified/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/v-btf-unified/work/functions/11626/entry.bc -o /workspaces/repository/.build/v-btf-unified/work/functions/11626/entry-0.bc
- `v-btf-unified-20261005/types-only/14958-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-btf-unified/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/v-btf-unified/work/functions/14958/entry.bc -o /workspaces/repository/.build/v-btf-unified/work/functions/14958/entry-0.bc

Observed results (source statements, including failed attempts):

- `v-btf-unified-20261005/types-only/3570-entry-0.log`: LLVM ERROR: scalar slot lowering: find_task_by_pid_ns: slot_result_not_u32_or_void
- `v-btf-unified-20261005/types-only/11626-entry-0.log`: LLVM ERROR: scalar slot lowering: pcpu_block_update: slot_argument_not_scalar
- `v-btf-unified-20261005/types-only/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-btf-unified/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/v-btf-unified/work/functions/3570/entry.bc -o /workspaces/repository/.build/v-btf-unified/work/functions/3570/entry-0.bc
- `v-btf-unified-20261005/types-only/12042-entry.json`: vm_stat_account.arguments[0]=ptr
- `v-btf-unified-20261005/BTF-UNIFIED.md`: plugin and all six slot tests pass after the fix. No ELF repair is used.
- `v-btf-unified-20261005/BTF-UNIFIED.md`: finds zero callx, R11 operands or invalid terminal forms.
- `v-btf-unified-20261005/BTF-UNIFIED.md`: classes 101/57/512, and was not reloaded or augmented by this result.**

The extract contains 9,507 observation/field/table rows from 633 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,031 regular files and read 2,719 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-btf-unified-20261005.tar.gz.001.csv](v-btf-unified-20261005.tar.gz.001.csv), [v-btf-unified-20261005.tar.gz.002.csv](v-btf-unified-20261005.tar.gz.002.csv).
