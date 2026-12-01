# v-indexed-nominal-writers-20261015

Recorded 2026-10-10 from `results/v-indexed-nominal-writers-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/INDEXED-NOMINAL-WRITERS-20261015.md](../../../experiments/v-verifier/INDEXED-NOMINAL-WRITERS-20261015.md):

> Raw: `results/v-indexed-nominal-writers-20261015/`, `verdicts-3.json.gz`, `kvm/3.{serial,tar}.gz`, frozen `checks.tar.gz`. Guest1's132 loads inherited stale operation IDs from older prepared IR; guest2's126 loads tested the preceding writer candidate. Both remain diagnostic. Final units are selected freshly from canonical IR and bound to U's image; canonical IR/BTF/images are read in place.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-indexed-nominal-writers-20261015/archive-files.json.gz`: return-controls/layout-mismatch.bc.bytes=10448
- `v-indexed-nominal-writers-20261015/archive-files.json.gz`: return-controls/layout-mismatch.bc.sha256=453ab1ab19f0a915dfa4f8c7b510cda2ed9391ef4bffac1c8e65dbd9824b9714
- `v-indexed-nominal-writers-20261015/archive-files.json.gz`: return-controls/layout-mismatch-llc.log.bytes=0
- `v-indexed-nominal-writers-20261015/verdicts-2.json.gz`: [125].subprogram_verdicts[0].verdict=admitted
- `v-indexed-nominal-writers-20261015/verdicts-2.json.gz`: [125].failed_subprogram=null
- `v-indexed-nominal-writers-20261015/verdicts-2.json.gz`: [125].own_body_verdict=admitted

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 294 regular files and read 149 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-indexed-nominal-writers-20261015.001.csv](v-indexed-nominal-writers-20261015.001.csv), [v-indexed-nominal-writers-20261015.002.csv](v-indexed-nominal-writers-20261015.002.csv), [v-indexed-nominal-writers-20261015.003.csv](v-indexed-nominal-writers-20261015.003.csv), [v-indexed-nominal-writers-20261015.004.csv](v-indexed-nominal-writers-20261015.004.csv), [v-indexed-nominal-writers-20261015.005.csv](v-indexed-nominal-writers-20261015.005.csv), [v-indexed-nominal-writers-20261015.006.csv](v-indexed-nominal-writers-20261015.006.csv), [v-indexed-nominal-writers-20261015.007.csv](v-indexed-nominal-writers-20261015.007.csv).
