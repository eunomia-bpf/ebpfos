# proto-entry-object-fields-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-entry-object-fields-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/typed-memory/entry-object-fields/README.md](../../../experiments/proto/archive/typed-memory/entry-object-fields/README.md):

> Analysis, summary, cases,
> stages, bindings, admission
> and attempts. Raw is compressed and retained under
> `results/proto-entry-object-fields-20261011-02/`; the analysis also cites the
> initial host build failure in `results/proto-entry-object-fields-20261011-01/`.
> No product, kernel, image or verifier change was made.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-entry-object-fields-20261011-01/component-build.log.gz`: error: symbol 'license' is already defined
- `proto-entry-object-fields-20261011-01/component-build.log.gz`: error: license changed binding to STB_GLOBAL
- `proto-entry-object-fields-20261011-01/native-disassembly.log.gz`: 647: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-entry-object-fields-20261011-01/failure.log.gz`: RuntimeError: component-build: error: symbol 'license' is already defined
- `proto-entry-object-fields-20261011-01/failure.log.gz`: error: license changed binding to STB_GLOBAL
- `proto-entry-object-fields-20261011-01/failure.log.gz`: error: symbol 'license' is already defined

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 18 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-entry-object-fields-20261011-01.tar.gz.001.csv](proto-entry-object-fields-20261011-01.tar.gz.001.csv).
