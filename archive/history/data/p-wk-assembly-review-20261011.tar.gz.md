# p-wk-assembly-review-20261011.tar.gz

Recorded 2026-10-10 from `results/p-wk-assembly-review-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> WK `002309` CSV extracts the same 120 selected
> names from `results/wk-20261011T002309Z/{assembly-report.json,auxiliary-functions.jsonl}.gz`
> and compares each admission with `wk-assembly-222602.csv`. All named verdicts
> are unchanged. This is analysis of WK's retained run, without another build,
> load or execution; the source snapshot predates the two latest P repairs.
> The source-selection CSV and
> `results/p-wk-assembly-review-20261011.tar.gz` retain a repeated wrong numeric
> selection and its named correction. Only `disable_trace_on_warning` was
> requested; its source LEA reads RIP and needs a code-address binding. These
> are host extraction diagnostics, not a new lowering or admission.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-wk-assembly-review-20261011.tar.gz.001.csv](p-wk-assembly-review-20261011.tar.gz.001.csv).
