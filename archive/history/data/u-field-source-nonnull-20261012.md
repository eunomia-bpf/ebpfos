# u-field-source-nonnull-20261012

Recorded 2026-10-10 from `results/u-field-source-nonnull-20261012`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u field source nonnull 20261012. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-field-source-nonnull-20261012/initial-verified-controls.log.gz`: AssertionError: {'btf_id': '2', 'type': 'node', 'field': 'next', 'offset': '0', 'writes': '2', 'nulls': '0', 'maybe': '0', 'nonnull_candidates': '2', 'initializers': '0', 'unknown_writers': '0', 'candidate_nonnull': '1', 'effective_nullable': '1', 'proof_obligation': 'verify_all_writers_and_construction_publication', 'integer_addresses': '0'}
- `u-field-source-nonnull-20261012/arguments-test.log.gz`: mismatch select of independently source-guarded formals observed:
- `u-field-source-nonnull-20261012/postconditions-verified.log.gz`: {"argv": ["python3", "tools/componentizer/idioms/test_pointer_field_postconditions.py", "--tool", ".build/u-field-source-nonnull/field-tool", "--out", ".build/u-field-source-nonnull/postconditions-verified-final"], "rc": 0}
- `u-field-source-nonnull-20261012/new-fixture-writes.tsv.gz`: outcomes[0].status=global
- `u-field-source-nonnull-20261012/new-fixture-writes.tsv.gz`: outcomes[1].status=global
- `u-field-source-nonnull-20261012/facts-controls.log.gz`: AssertionError: ('guarded-select', {'btf_id': '2', 'type': 'node', 'field': 'next', 'offset': '0', 'writes': '2', 'nulls': '0', 'maybe': '1', 'nonnull_candidates': '1', 'initializers': '0', 'unknown_writers': '0', 'candidate_nonnull': '0', 'effective_nullable': '1', 'proof_obligation': 'verify_all_writers_and_construction_publication', 'integer_addresses': '0'})
- `u-field-source-nonnull-20261012/facts-verified.log.gz`: {"argv": ["python3", "tools/componentizer/idioms/test_pointer_field_facts.py", "--tool", ".build/u-field-source-nonnull/field-tool", "--out", ".build/u-field-source-nonnull/facts-verified-final"], "rc": 0}
- `u-field-source-nonnull-20261012/facts-verified.log.gz`: POINTER_FACT_CONTROLS passed=36 deterministic=1 source_unchanged=1 read_promotions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 47 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-field-source-nonnull-20261012/prior-optimizer-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-field-source-nonnull-20261012/new-fixture-facts.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-field-source-nonnull-20261012.001.csv](u-field-source-nonnull-20261012.001.csv).
