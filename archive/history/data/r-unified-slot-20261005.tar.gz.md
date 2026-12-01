# r-unified-slot-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-slot-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 1,744,896 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/UNIFIED.md](../../../docs/history/runtime-before-end-state/UNIFIED.md):

> P's loop pass now recognizes compiler-produced `ebpfos.route.context.entry`
> metadata as an L1 boundary. Without that support the native-only recognition
> skipped context entry re-entry. Context conversion runs first: checkpoint
> lowering may erase the original root and retain its private continuation.
> Four host integration tests cover actual scalar object emission, resumable
> service retention, discarded-export rejection before codegen and explicit
> wide-result rejection. Eight existing orchestration tests also pass. Raw:
> `results/r-unified-slot-20261005/{slot-tests,orchestration-tests}.log`.

Recorded command/input/tool observations:

- `r-unified-slot-20261005/2735-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/unified-current/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/r-f696-route/unified/functions/2735/entry.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/2735/entry-0.bc
- `r-unified-slot-20261005/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/unified-current/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/r-f696-route/unified/functions/3570/entry.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/3570/entry-0.bc
- `r-unified-slot-20261005/14110-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/unified-current/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/r-f696-route/unified/functions/14110/entry.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/14110/entry-0.bc

Observed results (source statements, including failed attempts):

- `r-unified-slot-20261005/2735-entry-0.log`: LLVM ERROR: scalar slot lowering: get_task_exe_file: slot_result_not_u32_or_void
- `r-unified-slot-20261005/3570-entry-0.log`: LLVM ERROR: scalar slot lowering: find_task_by_pid_ns: slot_result_not_u32_or_void
- `r-unified-slot-20261005/2735-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/unified-current/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/r-f696-route/unified/functions/2735/entry.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/2735/entry-0.bc
- `r-unified-slot-20261005/10834-entry-0.log`: LLVM ERROR: scalar slot lowering: filemap_map_pages: slot_argument_not_scalar
- `r-unified-slot-20261005/10834-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/unified-current/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/r-f696-route/unified/functions/10834/entry.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/10834/entry-0.bc
- `r-unified-slot-20261005/6749-codegen.log`: <inline asm>:1:2: error: invalid register/token name

The extract contains 17,010 observation/field/table rows from 1035 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6,746 regular files and read 3,894 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-slot-20261005.tar.gz.001.csv](r-unified-slot-20261005.tar.gz.001.csv), [r-unified-slot-20261005.tar.gz.002.csv](r-unified-slot-20261005.tar.gz.002.csv), [r-unified-slot-20261005.tar.gz.003.csv](r-unified-slot-20261005.tar.gz.003.csv).
