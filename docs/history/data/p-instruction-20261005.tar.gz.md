# p-instruction-20261005.tar.gz

Recorded 2026-10-10 from `results/p-instruction-20261005.tar.gz`. Run date 2026-10-05 (name); lane P; stored allocation 21,676,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> An initial probe of `copy_mm` used an older comparison compiler that lacked
> the already-landed memory-loop rule. R's completed newer build already emits
> that root. The redundant memory-pass refactor was reverted; no extra pass or
> old Python generator was added. Its captured diagnosis and the older
> 18-root rebuild are retained as diagnostics, not a second cohort measurement.
>
> Raw output: `results/p-instruction-20261005.tar.gz`. No image or large IR is
> stored in the raw archive. Current objects are kept compressed under the
> active P build directory after verification; older P build outputs are retired.
>
> <a id="x86-narrow-move"></a>

Recorded command/input/tool observations:

- `p-instruction-20261005/affected/13123-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-active/instruction/functions/13123/10.bc -o /workspaces/repository/.build/p-x86-active/instruction/objects/13123.o
- `p-instruction-20261005/affected/13145-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-c775-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/p-x86-active/instruction/functions/13145/entry.bc -o /workspaces/repository/.build/p-x86-active/instruction/functions/13145/entry-0.bc
- `p-instruction-20261005/current-affected/13123-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-active/instruction/round/functions/13123/10.bc -o /workspaces/repository/.build/p-x86-active/instruction/round/objects/13123.o

Observed results (source statements, including failed attempts):

- `p-instruction-20261005/affected/12116-5.log`: indirect_target	dup_mmap	hw_failure_emergency_action_func	native_import
- `p-instruction-20261005/affected/12116-5.log`: indirect_target	__SCT__amd_pmu_branch_add	hw_failure_emergency_action_func	native_import
- `p-instruction-20261005/affected/12116-5.log`: indirect_target	dup_mmap	error	native_import
- `p-instruction-20261005/affected/12116-5.log`: indirect_target	__SCT__amd_pmu_branch_add	error	native_import
- `p-instruction-20261005/target/outcomes.tsv`: outcomes[0].first_failure_stage=codegen
- `p-instruction-20261005/target/outcomes.tsv`: outcomes[0].first_failure=LLVM ERROR: Not supported instr: <MCInst 1536 <MCOperand Reg:2> <MCOperand Reg:10> <MCOperand Imm:0>>
- `p-instruction-20261005/target/summary.json`: failures.codegen=1

The extract contains 134,297 observation/field/table rows from 905 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,445 regular files and read 1,827 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-instruction-20261005/affected/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-instruction-20261005/affected/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-instruction-20261005/affected.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-instruction-20261005/current-affected/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-instruction-20261005/current-affected/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-instruction-20261005/current-affected.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-instruction-20261005/stage-memory.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-instruction-20261005/stages/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-instruction-20261005.tar.gz.001.csv](p-instruction-20261005.tar.gz.001.csv), [p-instruction-20261005.tar.gz.002.csv](p-instruction-20261005.tar.gz.002.csv), [p-instruction-20261005.tar.gz.003.csv](p-instruction-20261005.tar.gz.003.csv), [p-instruction-20261005.tar.gz.004.csv](p-instruction-20261005.tar.gz.004.csv), [p-instruction-20261005.tar.gz.005.csv](p-instruction-20261005.tar.gz.005.csv), [p-instruction-20261005.tar.gz.006.csv](p-instruction-20261005.tar.gz.006.csv), [p-instruction-20261005.tar.gz.007.csv](p-instruction-20261005.tar.gz.007.csv), [p-instruction-20261005.tar.gz.008.csv](p-instruction-20261005.tar.gz.008.csv), [p-instruction-20261005.tar.gz.009.csv](p-instruction-20261005.tar.gz.009.csv), [p-instruction-20261005.tar.gz.010.csv](p-instruction-20261005.tar.gz.010.csv), [p-instruction-20261005.tar.gz.011.csv](p-instruction-20261005.tar.gz.011.csv), [p-instruction-20261005.tar.gz.012.csv](p-instruction-20261005.tar.gz.012.csv), [p-instruction-20261005.tar.gz.013.csv](p-instruction-20261005.tar.gz.013.csv), [p-instruction-20261005.tar.gz.014.csv](p-instruction-20261005.tar.gz.014.csv), [p-instruction-20261005.tar.gz.015.csv](p-instruction-20261005.tar.gz.015.csv).
