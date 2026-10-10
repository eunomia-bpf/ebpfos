# p-inner-iterators-20261005.tar.gz

Recorded 2026-10-10 from `results/p-inner-iterators-20261005.tar.gz`. Run date 2026-10-05 (name); lane P; stored allocation 10,670,080 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Raw: **`results/p-inner-iterators-20261005.tar.gz`**: census, both producer
> snapshots, native tests, compiler rows/failures, original regression replay,
> control and final matching-image guests, counters and object comparisons.
> An initial large-bound test used a retired default plugin path and failed;
> the explicit final plugin rerun passed, with both logs retained. Completed
> outputs are compressed; large IR/images stay outside results. Removed Python
> generators were neither restored nor called.

Recorded command/input/tool observations:

- `p-inner-iterators-20261005/affected/11178-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-active/current/functions/11178/11.bc -o /workspaces/repository/.build/p-x86-active/current/objects/11178.o
- `p-inner-iterators-20261005/affected/12281-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-array-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/p-x86-active/current/functions/12281/entry.bc -o /workspaces/repository/.build/p-x86-active/current/functions/12281/entry-0.bc
- `p-inner-iterators-20261005/affected/12644-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-active/current/functions/12644/11.bc -o /workspaces/repository/.build/p-x86-active/current/objects/12644.o

Observed results (source statements, including failed attempts):

- `p-inner-iterators-20261005/affected/11178-5.log`: indirect_target	folio_batch_move_lru	__bpf_trace_bpf_xdp_link_attach_failed	native_import
- `p-inner-iterators-20261005/affected/11178-5.log`: indirect_target	folio_batch_move_lru	__probestub_bpf_xdp_link_attach_failed	native_import
- `p-inner-iterators-20261005/affected/11178-5.log`: indirect_target	folio_batch_move_lru	__probestub_x86_fpu_xstate_check_failed	native_import
- `p-inner-iterators-20261005/summary.md`: the explicit final plugin rerun passed, with both logs retained. Completed
- `p-inner-iterators-20261005/summary.md`: outputs are compressed; large IR/images stay outside results. Removed Python
- `p-inner-iterators-20261005/summary.md`: generators were neither restored nor called.

The extract contains 88,520 observation/field/table rows from 2740 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,845 regular files and read 5,812 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-inner-iterators-20261005/affected.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-inner-iterators-20261005/final/affected.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-inner-iterators-20261005.tar.gz.001.csv](p-inner-iterators-20261005.tar.gz.001.csv), [p-inner-iterators-20261005.tar.gz.002.csv](p-inner-iterators-20261005.tar.gz.002.csv), [p-inner-iterators-20261005.tar.gz.003.csv](p-inner-iterators-20261005.tar.gz.003.csv), [p-inner-iterators-20261005.tar.gz.004.csv](p-inner-iterators-20261005.tar.gz.004.csv), [p-inner-iterators-20261005.tar.gz.005.csv](p-inner-iterators-20261005.tar.gz.005.csv), [p-inner-iterators-20261005.tar.gz.006.csv](p-inner-iterators-20261005.tar.gz.006.csv), [p-inner-iterators-20261005.tar.gz.007.csv](p-inner-iterators-20261005.tar.gz.007.csv), [p-inner-iterators-20261005.tar.gz.008.csv](p-inner-iterators-20261005.tar.gz.008.csv), [p-inner-iterators-20261005.tar.gz.009.csv](p-inner-iterators-20261005.tar.gz.009.csv), [p-inner-iterators-20261005.tar.gz.010.csv](p-inner-iterators-20261005.tar.gz.010.csv), [p-inner-iterators-20261005.tar.gz.011.csv](p-inner-iterators-20261005.tar.gz.011.csv), [p-inner-iterators-20261005.tar.gz.012.csv](p-inner-iterators-20261005.tar.gz.012.csv).
