# pp-owner-controls-20261016-01

Recorded 2026-10-10 from `results/pp-owner-controls-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/binding-lookup-interned-metadata-kind.md](../../../docs/lessons/binding-lookup-interned-metadata-kind.md):

> The factory-source discovery/CSVs
> finds another way to mutate the output context: parsing an analysis-only
> allocation module interns `heapallocsite`. Explicit and discovered projections
> print the same instructions, but the latter serializes 42 metadata kinds
> instead of 41. Parse the analysis-only module in a separate LLVMContext;
> no cross-module IR linking is needed for this source association. Final host
> controls retain both structural IR equality and byte-identical bitcode.
> `results/pp-owner-controls-20261016-01/` retains the first byte-check failure,
> original test, both outputs and bcanalyzer dumps. Attempt02 checks source
> behavior but omits the byte assertion; final03 restores it with the context
> repair. The repaired real Linux projection also matches the preceding explicit
> projection. These host facts supply no extra verifier or runtime credit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-owner-controls-20261016-01/parity-failure.log.gz`: AssertionError: discovered and explicit projection bitcode differ; byte comparison is not structural IR comparison.
- `pp-owner-controls-20261016-01/valid-projection-bcanalyzer.log.gz`: Summary of .build/pp-owner-host-20261016-01/owner-fixtures/valid-projection.bc:
- `pp-owner-controls-20261016-01/valid-projection-bcanalyzer.log.gz`: Per-block Summary:
- `pp-owner-controls-20261016-01/explicit-bcanalyzer.log.gz`: Summary of .build/pp-owner-host-20261016-01/owner-fixtures/explicit.bc:
- `pp-owner-controls-20261016-01/explicit-bcanalyzer.log.gz`: Per-block Summary:

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 84 regular files and read 52 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-owner-controls-20261016-01.001.csv](pp-owner-controls-20261016-01.001.csv).
