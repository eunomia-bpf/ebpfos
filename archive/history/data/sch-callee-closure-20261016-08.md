# sch-callee-closure-20261016-08

Recorded 2026-10-10 from `results/sch-callee-closure-20261016-08`. Run date 2026-10-16 (name); workstream SCH. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/callee-closure-readback.md](../../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/callee-closure-readback.md):

> Primary227d4b1f8,raw `results/sch-callee-closure-20261016-08/`. Actual source configuration is SC8459 Linux7.1.8#6 imageaeda2428a840/ELF77147199900a,LLVM18.1.3/BPFv4,historical2048-versus-upstream256 subprogram cap. No runtime activation/workload/state differential or per-call cost is measured. Current WK221501 independently measures the full827 cohort on this image.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sch-callee-closure-20261016-08/attributed-results.json.gz`: [0].failed_subprogram=null
- `sch-callee-closure-20261016-08/attributed-results.json.gz`: [1].failed_subprogram=null
- `sch-callee-closure-20261016-08/cache-metrics.json.gz`: elapsed_seconds=0.009489943273365498
- `sch-callee-closure-20261016-08/attributed-results.json.gz`: [0].own_body_verdict=not_checked
- `sch-callee-closure-20261016-08/subprograms.json.gz`: [5].verdict=rejected
- `sch-callee-closure-20261016-08/subprograms.json.gz`: [6].verdict=rejected
- `sch-callee-closure-20261016-08/subprograms.json.gz`: [7].verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 823 regular files and read 753 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sch-callee-closure-20261016-08.001.csv](sch-callee-closure-20261016-08.001.csv), [sch-callee-closure-20261016-08.002.csv](sch-callee-closure-20261016-08.002.csv), [sch-callee-closure-20261016-08.003.csv](sch-callee-closure-20261016-08.003.csv).
