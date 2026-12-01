# i-entry-bridge-20261005-combined.tar.gz

Recorded 2026-10-10 from `results/i-entry-bridge-20261005-combined.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 13,914,112 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> The complete combined run uses R's committed fentry attribute fix (92b0aae1),
> I's typed dispatch and preserved native entries. It completes at **778 built /
> 42 entry / 0 link / 2 lowering / 209 codegen failures**. Paired against R's
> fentry-only run (369 built / 523 link / 95 codegen / 42 entry / 2 lowering),
> 416 former link failures build, 107 reach codegen failure, and 7 former builds
> fail codegen: **net +409 built**. All prior 95 codegen failures remain. This run
> does not yet use the new scalar slot bridge. Raw configs, identities, paired
> transitions and tables are in `results/i-entry-bridge-20261005/combined/`;
> complete logs and objects are archived in
> `results/i-entry-bridge-20261005-combined.tar.gz` to reclaim shared disk.

Recorded command/input/tool observations:

- `results/i-entry-bridge-20261005/combined/10724-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/i-indirect/entry-preserved-cohort/functions/10724/5.bc -o /workspaces/repository/.build/i-indirect/entry-preserved-cohort/objects/10724.o
- `results/i-entry-bridge-20261005/combined/12603-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/i-indirect/entry-preserved-cohort/functions/12603/5.bc -o /workspaces/repository/.build/i-indirect/entry-preserved-cohort/objects/12603.o
- `results/i-entry-bridge-20261005/combined/13283-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/i-indirect/entry-preserved-cohort/functions/13283/5.bc -o /workspaces/repository/.build/i-indirect/entry-preserved-cohort/objects/13283.o

Observed results (source statements, including failed attempts):

- `results/i-entry-bridge-20261005/combined/10724-codegen.log`: LLVM ERROR: unimplemented opcode: 22
- `results/i-entry-bridge-20261005/combined/12329-codegen.log`: error: <unknown>:0:0: in function ebpfos_function_entry ptr (ptr, ptr, ptr, i64, i64, ptr): stack arguments are not supported
- `results/i-entry-bridge-20261005/combined/10724-codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/i-indirect/entry-preserved-cohort/functions/10724/5.bc'.
- `results/i-entry-bridge-20261005/combined/10724-codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@uprobe_copy_process'
- `results/i-entry-bridge-20261005/combined/5480-4.log`: indirect_target	__SCT__x86_pmu_stop_scheduling	iget_failed	native_import
- `results/i-entry-bridge-20261005/combined/12573-entry.json`: __free_slab.error=native_btf_function_count_0
- `results/i-entry-bridge-20261005/combined/6749-codegen.log`: <inline asm>:1:2: error: invalid register/token name

The extract contains 49,588 observation/field/table rows from 1033 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 16,923 regular files and read 8,978 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-entry-bridge-20261005-combined.tar.gz.001.csv](i-entry-bridge-20261005-combined.tar.gz.001.csv), [i-entry-bridge-20261005-combined.tar.gz.002.csv](i-entry-bridge-20261005-combined.tar.gz.002.csv), [i-entry-bridge-20261005-combined.tar.gz.003.csv](i-entry-bridge-20261005-combined.tar.gz.003.csv), [i-entry-bridge-20261005-combined.tar.gz.004.csv](i-entry-bridge-20261005-combined.tar.gz.004.csv), [i-entry-bridge-20261005-combined.tar.gz.005.csv](i-entry-bridge-20261005-combined.tar.gz.005.csv), [i-entry-bridge-20261005-combined.tar.gz.006.csv](i-entry-bridge-20261005-combined.tar.gz.006.csv), [i-entry-bridge-20261005-combined.tar.gz.007.csv](i-entry-bridge-20261005-combined.tar.gz.007.csv), [i-entry-bridge-20261005-combined.tar.gz.008.csv](i-entry-bridge-20261005-combined.tar.gz.008.csv), [i-entry-bridge-20261005-combined.tar.gz.009.csv](i-entry-bridge-20261005-combined.tar.gz.009.csv).
