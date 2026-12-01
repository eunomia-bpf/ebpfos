# v-typed-input-allocation-20261015

Recorded 2026-10-10 from `results/v-typed-input-allocation-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/TYPED-INPUT-ALLOCATION-20261015.md](../../../experiments/v-verifier/TYPED-INPUT-ALLOCATION-20261015.md):

> Raw: `results/v-typed-input-allocation-20261015/`, frozen `checks.tar.gz`, `candidate.patch.gz`, `verdicts-2.json.gz`, `kvm/2.{serial,tar}.gz`. The first122-load guest wrongly excluded6935 dependency-table rows from the boundary instead of the827 module originals; its missing bindings are diagnostic only. Both guests remain saved. No production compiler, kernel, per-CPU or runtime change is landed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-typed-input-allocation-20261015/archive-files.json.gz`: host-controls/layout-mismatch.bc.bytes=10468
- `v-typed-input-allocation-20261015/archive-files.json.gz`: host-controls/layout-mismatch.bc.sha256=0f1089cf69954aff136827ea019d3343830ab761c183be5325003e34d7250a7f
- `v-typed-input-allocation-20261015/archive-files.json.gz`: wk-tools/loop-counts.so.bytes=902104
- `v-typed-input-allocation-20261015/archive-files.json.gz`: wk-tools/loop-counts.so.sha256=68f3954503e30eca055655a402e54193ed5757b3b3fb6369ce8ea4faee63603d
- `v-typed-input-allocation-20261015/verdicts-2.json.gz`: [121].subprogram_verdicts[0].instruction=76
- `v-typed-input-allocation-20261015/verdicts-2.json.gz`: [121].failed_subprogram=dattrs_equal
- `v-typed-input-allocation-20261015/verdicts-2.json.gz`: [121].own_body_verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 143 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-typed-input-allocation-20261015.001.csv](v-typed-input-allocation-20261015.001.csv), [v-typed-input-allocation-20261015.002.csv](v-typed-input-allocation-20261015.002.csv), [v-typed-input-allocation-20261015.003.csv](v-typed-input-allocation-20261015.003.csv).
