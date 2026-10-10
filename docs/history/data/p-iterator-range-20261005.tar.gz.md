# p-iterator-range-20261005.tar.gz

Recorded 2026-10-10 from `results/p-iterator-range-20261005.tar.gz`. Run date 2026-10-05 (name); lane P; stored allocation 4,108,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Raw: **`results/p-iterator-range-20261005.tar.gz`**: final recipe, patch,
> 83 build rows/logs, all 761 stock loads, both guests, counters and comparisons,
> plus native tests and the discarded host attempts. Large IR/images stay outside
> results; completed guest/function outputs and superseded P objects are retired.

Recorded command/input/tool observations:

- `p-iterator-range-20261005/aborted-6dff/affected/14448-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-active/iterator-range/functions/14448/10.bc -o /workspaces/repository/.build/p-x86-active/iterator-range/objects/14448.o
- `p-iterator-range-20261005/aborted-6dff/affected/2745-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-active/iterator-range/functions/2745/10.bc -o /workspaces/repository/.build/p-x86-active/iterator-range/objects/2745.o
- `p-iterator-range-20261005/aborted-6dff/affected/2949-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-x86-active/iterator-range/functions/2949/10.bc -o /workspaces/repository/.build/p-x86-active/iterator-range/objects/2949.o

Observed results (source statements, including failed attempts):

- `p-iterator-range-20261005/aborted-6dff/affected/11177-5.log`: indirect_target	folio_batch_move_lru	__bpf_trace_bpf_xdp_link_attach_failed	native_import
- `p-iterator-range-20261005/aborted-6dff/affected/11177-5.log`: indirect_target	folio_batch_move_lru	__probestub_bpf_xdp_link_attach_failed	native_import
- `p-iterator-range-20261005/aborted-6dff/affected/11177-5.log`: indirect_target	folio_batch_move_lru	__probestub_x86_fpu_xstate_check_failed	native_import
- `p-iterator-range-20261005/stock/stock-loads.tsv`: outcomes[760].failure=other_verifier_or_interleaved
- `p-iterator-range-20261005.tar.gz:artifact-counts`: regular_files=7809
- `p-iterator-range-20261005.tar.gz:artifact-counts`: member_bytes=15144593

The extract contains 62,436 observation/field/table rows from 1868 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7,809 regular files and read 4,846 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-iterator-range-20261005/aborted-6dff/affected.tsv: 12 rows disagree with the table header
- p-iterator-range-20261005/aborted-6dff/affected.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-iterator-range-20261005/affected.tsv: 11 rows disagree with the table header
- p-iterator-range-20261005/affected.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-iterator-range-20261005.tar.gz.001.csv](p-iterator-range-20261005.tar.gz.001.csv), [p-iterator-range-20261005.tar.gz.002.csv](p-iterator-range-20261005.tar.gz.002.csv), [p-iterator-range-20261005.tar.gz.003.csv](p-iterator-range-20261005.tar.gz.003.csv), [p-iterator-range-20261005.tar.gz.004.csv](p-iterator-range-20261005.tar.gz.004.csv), [p-iterator-range-20261005.tar.gz.005.csv](p-iterator-range-20261005.tar.gz.005.csv), [p-iterator-range-20261005.tar.gz.006.csv](p-iterator-range-20261005.tar.gz.006.csv), [p-iterator-range-20261005.tar.gz.007.csv](p-iterator-range-20261005.tar.gz.007.csv), [p-iterator-range-20261005.tar.gz.008.csv](p-iterator-range-20261005.tar.gz.008.csv).
