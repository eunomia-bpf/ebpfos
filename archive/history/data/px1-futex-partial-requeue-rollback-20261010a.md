# px1-futex-partial-requeue-rollback-20261010a

Recorded 2026-10-10 from `results/px1-futex-partial-requeue-rollback-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 69,632 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/futex-partial-requeue-rollback/README.md](../../../experiments/proto/archive/process-versions/futex-partial-requeue-rollback/README.md):

> Compressed raw logs, commands and checked analysis.
> One input-device notice split record 7; `analysis.json` records exact removal
> only from parsing view and checks all records. Raw/runner's partial summary
> unchanged; results untracked, image read in place, temporary executable/initramfs
> removed; no batch.
> Full report/reproduction.
> Preservation audit.

Recorded command/input/tool observations:

- `px1-futex-partial-requeue-rollback-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-futex-partial-requeue-rollback-20261010a/summary.txt`: PX1_PARTIAL index=0 policy=0 slot=0 target_offset=4 forward=0 reverse=0 candidate_first=1 reference_first=1 candidate1_key=0 candidate2_key=0 candidate3_key=1 membership_restored=1 next_restored=1 values_retained=1 final_value=7 unmatched_wake=0 forward_ns=0 reverse_ns=0 quiet_ns=5249230 wake_ns=23250 return_ns=55280 reference_return_ns=34150 threads_joined=6 live_waiters=0 error=0
- `px1-futex-partial-requeue-rollback-20261010a/summary.txt`: PX1_PARTIAL index=1 policy=0 slot=1 target_offset=512 forward=0 reverse=0 candidate_first=1 reference_first=1 candidate1_key=0 candidate2_key=0 candidate3_key=1 membership_restored=1 next_restored=1 values_retained=1 final_value=7 unmatched_wake=0 forward_ns=0 reverse_ns=0 quiet_ns=5289990 wake_ns=85910 return_ns=156500 reference_return_ns=49370 threads_joined=6 live_waiters=0 error=0
- `px1-futex-partial-requeue-rollback-20261010a/summary.txt`: PX1_PARTIAL index=2 policy=0 slot=2 target_offset=1020 forward=0 reverse=0 candidate_first=1 reference_first=1 candidate1_key=0 candidate2_key=0 candidate3_key=1 membership_restored=1 next_restored=1 values_retained=1 final_value=7 unmatched_wake=0 forward_ns=0 reverse_ns=0 quiet_ns=5274350 wake_ns=23370 return_ns=144640 reference_return_ns=45240 threads_joined=6 live_waiters=0 error=0
- `px1-futex-partial-requeue-rollback-20261010a/analysis.json`: rows[31].error=0
- `px1-futex-partial-requeue-rollback-20261010a:artifact-counts`: regular_files=6
- `px1-futex-partial-requeue-rollback-20261010a:artifact-counts`: member_bytes=47872

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-futex-partial-requeue-rollback-20261010a.001.csv](px1-futex-partial-requeue-rollback-20261010a.001.csv).
