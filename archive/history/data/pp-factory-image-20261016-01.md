# pp-factory-image-20261016-01

Recorded 2026-10-10 from `results/pp-factory-image-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/factory-analysis.md](../../archive/experiments/pp-process-versions/factory-analysis.md):

> The first image/pair (`results/pp-factory-image-20261016-01/`,
> `results/pp-factory-20261016-01/`) also passes. Review removes an unused reserved-field
> refusal before the final build. Refresh02 stops at a pre-existing linker-output
> directory, before producing an image or running KVM. Refresh03 links but reuses
> an old initcall selector: line486 instead of the rebuilt object's line485. Its
> native guest (`results/pp-factory-20261016-02/`) stops at preparation return4,
> before any PP workload; its compiled arm is unexecuted. ELF extraction places
> the PP initcall outside the initialization range. The final refresh regenerates
> Linux's selector from the rebuilt archive; the identical owner object then has
> its initcall inside that range and both guests pass. Old copied outputs in the
> stopped refresh remain labelled as base inputs, not new images.
> Initialization repair, all attempts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-factory-image-20261016-01/image/linux-zoffset-symbols.log.gz`: 0000000000336f50 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 59 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-factory-image-20261016-01.001.csv](pp-factory-image-20261016-01.001.csv).
