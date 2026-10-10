# p-loop-next-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-next-20261005.tar.gz`. Run date 2026-10-05 (name); lane P; stored allocation 6,664,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Raw: **`results/p-loop-next-20261005.tar.gz`** contains the producer patch and
> recipe, census and MC diagnostic sources, native comparisons, all affected
> build results, full stock loads, the composed guest and verdict comparison.
> Large IR/images remain outside results. Completed P guest/function outputs
> and the superseded object archive are retired after compression. Removed
> product Python generators are neither restored nor called.

Recorded command/input/tool observations:

- `p-loop-next-20261005/affected/1355-codegen.log.gz`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-active/next/functions/1355/11.bc -o /workspaces/repository/.build/p-x86-active/next/objects/1355.o
- `p-loop-next-20261005/affected/1359-codegen.log.gz`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-active/next/functions/1359/11.bc -o /workspaces/repository/.build/p-x86-active/next/objects/1359.o
- `p-loop-next-20261005/affected/1363-codegen.log.gz`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-active/next/functions/1363/11.bc -o /workspaces/repository/.build/p-x86-active/next/objects/1363.o

Observed results (source statements, including failed attempts):

- `p-loop-next-20261005/affected/1355-5.log.gz`: indirect_target	__do_trace_x86_fpu_regs_activated	__SCT__tp_func_bpf_xdp_link_attach_failed	static_adapter
- `p-loop-next-20261005/affected/1355-5.log.gz`: indirect_target	__do_trace_x86_fpu_regs_activated	__SCT__tp_func_x86_fpu_xstate_check_failed	static_adapter
- `p-loop-next-20261005/affected/1355-5.log.gz`: indirect_target	__do_trace_x86_fpu_regs_activated	__traceiter_bpf_xdp_link_attach_failed	native_import
- `p-loop-next-20261005/stock/stock-loads.tsv`: outcomes[759].failure=other_verifier_or_interleaved
- `p-loop-next-20261005/stock/stock-loads.tsv`: outcomes[760].failure=other_verifier_or_interleaved
- `p-loop-next-20261005/unlifted-source-sites.tsv`: rows=385

The extract contains 45,235 observation/field/table rows from 848 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,201 regular files and read 1,530 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-loop-next-20261005/affected.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-next-20261005/bit-sites.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-next-20261005/mc-residue.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-next-20261005/register-sites.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-loop-next-20261005/unlifted-source-sites.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-loop-next-20261005.tar.gz.001.csv](p-loop-next-20261005.tar.gz.001.csv), [p-loop-next-20261005.tar.gz.002.csv](p-loop-next-20261005.tar.gz.002.csv), [p-loop-next-20261005.tar.gz.003.csv](p-loop-next-20261005.tar.gz.003.csv), [p-loop-next-20261005.tar.gz.004.csv](p-loop-next-20261005.tar.gz.004.csv), [p-loop-next-20261005.tar.gz.005.csv](p-loop-next-20261005.tar.gz.005.csv), [p-loop-next-20261005.tar.gz.006.csv](p-loop-next-20261005.tar.gz.006.csv).
