# u-core-contracts-20261016

Recorded 2026-10-10 from `results/u-core-contracts-20261016`. Run date 2026-10-16 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/late-rules-readback.md](../../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/late-rules-readback.md):

> All26 actual ELF hashes and per-load field tables are checked,including U's distinction between compiler-unit and linked-driver authority tables. All14 final failure PCs/messages match complete unsaturated logs;open failures have no body-verdict credit. Core root-safe footers and the separately failing callee block remain distinct. The complete logs stay in producer raw `results/u-core-contracts-20261016/` and `results/sch-current-cpu-20261016-11/`;WK retains short actual failure excerpts,source CSVs,frozen reader andchecks under `results/wk-sched-compiler-refresh-20261016T234507Z/sched/late-rules-readback/`. This analysis andthree adjacent small CSVs cover the additions. No canonical IR/BTF/image copy,new build tree,compiler/verifier invocation,activation or timing sample.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-core-contracts-20261016/cohort.json`: [0].frontier_verdict=rejected
- `u-core-contracts-20261016/cohort.json`: [2].frontier_verdict=rejected
- `u-core-contracts-20261016/kvm-regressions.log`: regressions before __cond_resched_rwlock_read admitted None
- `u-core-contracts-20261016/kvm-regressions.log`: regressions before __cond_resched_rwlock_write admitted None
- `u-core-contracts-20261016/kvm-regressions.log`: regressions after __cond_resched_rwlock_read admitted None
- `u-core-contracts-20261016/kvm-poc/outcomes.json`: [9].admitted=false
- `u-core-contracts-20261016/kvm-poc/outcomes.json`: [9].failed_subprogram=null
- `u-core-contracts-20261016/kvm-poc/outcomes.json`: [9].own_body_verdict=not_checked

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 504 regular files and read 161 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-core-contracts-20261016.001.csv](u-core-contracts-20261016.001.csv).
