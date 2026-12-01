# px1-periodic-timer-rollback-20261010a

Recorded 2026-10-10 from `results/px1-periodic-timer-rollback-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/periodic-timer-rollback/README.md](../../../experiments/proto/archive/runtime/periodic-timer-rollback/README.md):

> Raw console/build/identity logs, commands and analysis.
> Image read in place; temporary executable/initramfs removed; no whole-image batch.
> Full record, command and epoll follow-up.
> Unread-count lesson.
> Preservation audit.

Recorded command/input/tool observations:

- `px1-periodic-timer-rollback-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-periodic-timer-rollback-20261010a/summary.txt`: PX1_TIMER_ABORT index=0 policy=0 fail_after=1 fields_written=1 pending_before=3 drained=0 prepared_ready=1 reported=4 reference=4 lost=0 old_fields_intact=1 candidate_published=0 phase_preserved=1 disarm_ns=0 warmup_ns=350262680 abort_ns=10150080 live_fds=0 error=0
- `px1-periodic-timer-rollback-20261010a/summary.txt`: PX1_TIMER_ABORT index=1 policy=0 fail_after=1 fields_written=1 pending_before=3 drained=0 prepared_ready=1 reported=4 reference=4 lost=0 old_fields_intact=1 candidate_published=0 phase_preserved=1 disarm_ns=0 warmup_ns=350225320 abort_ns=10116560 live_fds=0 error=0
- `px1-periodic-timer-rollback-20261010a/summary.txt`: PX1_TIMER_ABORT index=2 policy=0 fail_after=1 fields_written=1 pending_before=3 drained=0 prepared_ready=1 reported=4 reference=4 lost=0 old_fields_intact=1 candidate_published=0 phase_preserved=1 disarm_ns=0 warmup_ns=350152380 abort_ns=10333140 live_fds=0 error=0
- `px1-periodic-timer-rollback-20261010a/analysis.json`: policies.2.failure_positions[2]=3
- `px1-periodic-timer-rollback-20261010a:artifact-counts`: regular_files=6
- `px1-periodic-timer-rollback-20261010a:artifact-counts`: member_bytes=21884

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-periodic-timer-rollback-20261010a.001.csv](px1-periodic-timer-rollback-20261010a.001.csv).
