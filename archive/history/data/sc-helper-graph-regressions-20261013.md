# sc-helper-graph-regressions-20261013

Recorded 2026-10-10 from `results/sc-helper-graph-regressions-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/HELPER-GRAPH-REGRESSIONS-20261013.md](../../archive/experiments/sc-static-calls/HELPER-GRAPH-REGRESSIONS-20261013.md):

> Raw: `results/sc-helper-graph-regressions-20261013/`; key CSV. The actual LLVM 18.1.3 readers are WK's frozen `084455`/`140427` binaries. Only two selected source units are extracted and checked; no new compiler lowering, guest, canonical copy or per-closure fixture. Existing repair, CPU-read differential, updated priority ranking.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-helper-graph-regressions-20261013/regression-readback.json.gz`: regressions[3].state.failure_cause=dependency binding unresolved
- `sc-helper-graph-regressions-20261013/regression-readback.json.gz`: regressions[3].state.failure_owner=SC
- `sc-helper-graph-regressions-20261013/target-barriers-corrected.json.gz`: headline.own_body_admitted=3185
- `sc-helper-graph-regressions-20261013/target-barriers.json.gz`: headline.own_body_admitted=3185
- `sc-helper-graph-regressions-20261013/readback-final.log.gz`: "admitted": true,
- `sc-helper-graph-regressions-20261013/regression-readback.json.gz`: regressions[10].state.admitted=false
- `sc-helper-graph-regressions-20261013/regression-readback.json.gz`: regressions[11].state.admitted=false
- `sc-helper-graph-regressions-20261013/regression-readback.json.gz`: rank_counts_equal=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-helper-graph-regressions-20261013.001.csv](sc-helper-graph-regressions-20261013.001.csv).
