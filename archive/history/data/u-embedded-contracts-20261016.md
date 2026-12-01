# u-embedded-contracts-20261016

Recorded 2026-10-10 from `results/u-embedded-contracts-20261016`. Run date 2026-10-16 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u embedded contracts 20261016. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-embedded-contracts-20261016/kvm-regression.log`: before own rejected rc -13 PC 49 body dequeue_task_fair stop R2 type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_
- `u-embedded-contracts-20261016/interior-controls.log`: AssertionError: ('transitive', 'after', {('consume', 'arg:offset:8', 0), ('root', 'arg:nonnull', 0), ('consume', 'arg:trusted', 0), ('middle', 'arg:nullable', 0), ('middle', 'arg:trusted', 0)})
- `u-embedded-contracts-20261016/kvm-regression.log`: after own admitted rc -22 PC 92 body __do_trace_sched_util_est_cfs_tp stop arg#0 pointer type UNKNOWN  must point to scalar, or struct with scalar
- `u-embedded-contracts-20261016/kvm-regression/outcomes.json`: [1].subprogram_verdicts[1].instruction=92
- `u-embedded-contracts-20261016/kvm-regression/outcomes.json`: [1].failed_subprogram=__do_trace_sched_util_est_cfs_tp
- `u-embedded-contracts-20261016/kvm-regression/outcomes.json`: [1].own_body_verdict=admitted

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 64 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-embedded-contracts-20261016.001.csv](u-embedded-contracts-20261016.001.csv).
