# sc-protected-coverage-20261012T094459Z.tar.gz

Recorded 2026-10-10 from `results/sc-protected-coverage-20261012T094459Z.tar.gz`. Run date 2026-10-12T09:44:59Z (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/PROTECTED-CONTROL-SCHEMA-20261012.md](../../archive/experiments/sc-static-calls/PROTECTED-CONTROL-SCHEMA-20261012.md):

> The candidate cannot restore the four delay regressions: WK discovers bindings
> before unit extraction removes module assembly. Saved WK `082200` already
> lifts the INT3 selftest’s MOV32 writer but refuses its INT3 caller. P must
> record the resumed argument’s transport through the saved exception frame;
> SC can then consume that relation while retaining unknown entries/writers.
> APIC read/write and clock read remain open; current ranks.
>
> Key CSV. Raw commands, failed attempts,
> frozen sources and withdrawn patch: `results/sc-protected-coverage-20261012T094459Z/`,
> retained as `results/sc-protected-coverage-20261012T094459Z.tar.gz`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-protected-coverage-20261012T094459Z/after/tools/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `sc-protected-coverage-20261012T094459Z/after/tools/componentizer/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `sc-protected-coverage-20261012T094459Z/after/tools/componentizer/BTF-TYPES.md`: Build and run the C++ LLVM pass with the matching native BTF:
- `sc-protected-coverage-20261012T094459Z/after/tools/componentizer/BTF-TYPES.md`: -load-pass-plugin=.build/v-btf-types/btf-types.so \
- `sc-protected-coverage-20261012T094459Z/after/tools/componentizer/BTF-TYPES.md`: When its prototype changes, the C++ pass updates both
- `sc-protected-coverage-20261012T094459Z/suite-before.log`: phi_edge_span_refusals_and_write_overlays=pass
- `sc-protected-coverage-20261012T094459Z/suite-before.log`: nested_phi_intermediate_overlays_refusals=pass
- `sc-protected-coverage-20261012T094459Z/suite-before.log`: known_caller_storage_survives_exports_and_address_taken_open_inputs=pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,252 regular files and read 62 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-protected-coverage-20261012T094459Z/after/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-protected-coverage-20261012T094459Z/after/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-protected-coverage-20261012T094459Z/before/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-protected-coverage-20261012T094459Z/before/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-protected-coverage-20261012T094459Z.tar.gz.001.csv](sc-protected-coverage-20261012T094459Z.tar.gz.001.csv), [sc-protected-coverage-20261012T094459Z.tar.gz.002.csv](sc-protected-coverage-20261012T094459Z.tar.gz.002.csv), [sc-protected-coverage-20261012T094459Z.tar.gz.003.csv](sc-protected-coverage-20261012T094459Z.tar.gz.003.csv), [sc-protected-coverage-20261012T094459Z.tar.gz.004.csv](sc-protected-coverage-20261012T094459Z.tar.gz.004.csv).
