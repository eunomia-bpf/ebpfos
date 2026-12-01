# v-address-join-abi-20261011.tar.gz

Recorded 2026-10-10 from `results/v-address-join-abi-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/ADDRESS-JOIN-ABI-20261011.md](../../../experiments/v-verifier/ADDRESS-JOIN-ABI-20261011.md):

> Key CSV. Raw `results/v-address-join-abi-20261011/`, compressed alongside as `.tar.gz`. WK `111520Z` supplies 59 ABI error rows; its source query finds 267 pointer formals and 11 existing numeric matches. The `115921Z` compiler checkpoint retains 40 original failures plus one generated auxiliary: 211 original pointer formals, seven existing matches, zero added matches. Compiler-only movements supply no admission or single-rule credit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-address-join-abi-20261011/scoped/baseline/codegen.log`: error: <unknown>:0:0: in function init_header void (ptr, ptr, ptr, ptr, ptr, i64): stack arguments are not supported
- `v-address-join-abi-20261011/abi-rows.json`: [0].admitted=false
- `v-address-join-abi-20261011/abi-rows.json`: [0].own_body_admitted=false
- `v-address-join-abi-20261011/abi-rows.json`: [0].own_body_verdict=not_compiled
- `v-address-join-abi-20261011/summary.json`: prior_ABI_error_rows=59
- `v-address-join-abi-20261011/summary.json`: current_original_ABI_error_rows=40
- `v-address-join-abi-20261011/summary.json`: current_auxiliary_ABI_error_rows=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 64 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-address-join-abi-20261011.tar.gz.001.csv](v-address-join-abi-20261011.tar.gz.001.csv).
