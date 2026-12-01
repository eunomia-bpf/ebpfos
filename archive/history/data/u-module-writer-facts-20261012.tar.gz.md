# u-module-writer-facts-20261012.tar.gz

Recorded 2026-10-10 from `results/u-module-writer-facts-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/module-writer-facts-20261012.md](../../archive/experiments/u-imports/module-writer-facts-20261012.md):

> Raw `results/u-module-writer-facts-20261012/` retains compressed build and
> control logs, all three KVM outputs and `source-and-products.tar.gz` with
> the frozen analysis source, selected inputs, tables, executables and recipes.
> The expected old-analysis assertion failure is retained. An initial CSV
> extraction used a tab delimiter for a comma-separated control table; it was
> corrected before publishing this extract, with that failure recorded.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-module-writer-facts-20261012/initial-extract-failure.log.gz`: Initial CSV extraction used the TSV reader for checks.csv, which uses commas; KeyError: case. Corrected to csv.DictReader with its comma delimiter before publishing any extract.
- `u-module-writer-facts-20261012/baseline-host.log.gz`: AssertionError: ('module-asm-writer', {'btf_id': '2', 'type': 'node', 'field': 'next', 'offset': '0', 'writes': '1', 'nulls': '0', 'maybe': '0', 'nonnull_candidates': '1', 'initializers': '0', 'unknown_writers': '0', 'candidate_nonnull': '1', 'effective_nullable': '1', 'proof_obligation': 'verify_all_writers_and_construction_publication', 'integer_addresses': '0'})
- `u-module-writer-facts-20261012/final-host.log.gz`: POINTER_FACT_CONTROLS passed=22 deterministic=1 source_unchanged=1 read_promotions=0
- `u-module-writer-facts-20261012/fixed-host.log.gz`: POINTER_FACT_CONTROLS passed=22 deterministic=1 source_unchanged=1 read_promotions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 39 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-module-writer-facts-20261012.tar.gz.001.csv](u-module-writer-facts-20261012.tar.gz.001.csv).
