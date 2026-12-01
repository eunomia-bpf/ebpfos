# pp-factory-image-20261016-03

Recorded 2026-10-10 from `results/pp-factory-image-20261016-03`. Run date 2026-10-16 (name); lane PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/frozen-compiler-header-layout.md](../../../docs/dev/lessons/frozen-compiler-header-layout.md):

> The PP file-constructor refresh
> repeats the initcall trap after deleting one unnecessary C statement. The owner
> compiles and the native image links, but its selector still names line486 while
> the object emits line485. The four-byte pp_init record lands outside the actual
> level-seven initcall range. Native KVM then stops at the diagnostic device open,
> before any PP workload; the compiled arm is unexecuted. Raw image and guest:
> `results/pp-factory-image-20261016-03/`, `results/pp-factory-20261016-02/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-factory-image-20261016-03/image/linux-zoffset-symbols.log.gz`: 0000000000337d10 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 61 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-factory-image-20261016-03.001.csv](pp-factory-image-20261016-03.001.csv).
