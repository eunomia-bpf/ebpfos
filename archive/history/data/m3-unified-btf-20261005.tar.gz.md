# m3-unified-btf-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-unified-btf-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M3; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/m3-components/UNIFIED-BTF.md](../../../docs/history/retired-experiments/m3-components/UNIFIED-BTF.md):

> Raw: `results/m3-unified-btf-20261005/` (`before.json`, `after.json`,
> `prepared.json`, `codegen.json`, `inputs.json`, test logs, automatic delta scripts).
> Next: R includes these four functions in the complete build-once unified
> round, checks the objects in their running form and reports the single
> four-vCPU composed run. No legacy split-pipeline count is reused here.
> Arena compatibility provides isolation, not verification.

Recorded command/input/tool observations:

- `m3-unified-btf-20261005/do_brk_flags-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/m3-unified-btf/functions/12351/final.bc -o /workspaces/repository/.build/m3-unified-btf/objects/do_brk_flags.o
- `m3-unified-btf-20261005/splice_direct_to_actor-codegen.log`: 0.	Program arguments: opt -mtriple=bpf -load-pass-plugin=/workspaces/repository/.build/r-f696-route/callback-entry/indirect.so -passes=ebpfos-indirect-dispatch,verify /workspaces/repository/.build/m3-unified-btf/functions/14099/bound.bc -o /workspaces/repository/.build/m3-unified-btf/functions/14099/imports.bc

Observed results (source statements, including failed attempts):

- `m3-unified-btf-20261005/do_brk_flags-codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m3-unified-btf-20261005/splice_direct_to_actor-codegen.log`: LLVM ERROR: missing native address for indirect target: btf_id_cmp_func.10395
- `m3-unified-btf-20261005/prepared.json`: [0].reason=
- `m3-unified-btf-20261005/prepared.json`: [1].reason=
- `m3-unified-btf-20261005/prepared.json`: [2].reason=
- `m3-unified-btf-20261005/codegen.json`: [1].reason=LLVM ERROR: Not supported instr: <MCInst 26>
- `m3-unified-btf-20261005/codegen.json`: [2].reason=
- `m3-unified-btf-20261005/codegen.json`: [3].reason=LLVM ERROR: missing native address for indirect target: btf_id_cmp_func.10395

The extract contains 203 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 21 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m3-unified-btf-20261005.tar.gz.001.csv](m3-unified-btf-20261005.tar.gz.001.csv).
