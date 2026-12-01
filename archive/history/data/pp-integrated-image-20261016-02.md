# pp-integrated-image-20261016-02

Recorded 2026-10-10 from `results/pp-integrated-image-20261016-02`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/integrated-analysis.md](../../archive/experiments/pp-process-versions/integrated-analysis.md):

> Shared runtime,
> process calls,
> updates, costs,
> rebase, image types
> and adjacent tables are the extracts. Execution tables reproduce with
> `integrated_report.py --run results/pp-integrated-20261016-05 --out <directory>`;
> image/rebase tables with `integrated_image_report.py --image-run
> results/pp-integrated-image-20261016-02 --rt-image
> results/rt-export-symbol-20261016-01/execution-image/vmlinux --rebase-run
> results/pp-integrated-20261016-04 --out <directory>`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-integrated-image-20261016-02/image/linux-zoffset-symbols.log.gz`: 00000000003370a0 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 54 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-integrated-image-20261016-02.001.csv](pp-integrated-image-20261016-02.001.csv).
