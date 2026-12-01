# px1-timer-deadline-20261010a

Recorded 2026-10-10 from `results/px1-timer-deadline-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/timer-deadline-migration/README.md](../../../experiments/proto/archive/runtime/timer-deadline-migration/README.md):

> Raw console/build/identity logs, commands and analysis.
> Image read in place; temporary module/initramfs removed; no whole-image batch.
> Full record and command.
> Deadline-state lesson.
> Preservation audit.

Recorded command/input/tool observations:

- `px1-timer-deadline-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-timer-deadline-20261010a/summary.txt`: [    1.300264] PX1_DEADLINE index=0 policy=0 removed=0 overdue=0 observed_calls=0 repaired=0 old_calls=1 new_calls=0 bad_fields=0 cancel_ns=0 switch_ns=0 deadline_shift_ns=0 lateness_ns=41510 expiry_after_rearm_ns=0 observation_ns=0 old_active=0 new_active=0 callback_refs=0 error=0
- `px1-timer-deadline-20261010a/summary.txt`: [    1.507339] PX1_DEADLINE index=1 policy=0 removed=0 overdue=0 observed_calls=0 repaired=0 old_calls=1 new_calls=0 bad_fields=0 cancel_ns=0 switch_ns=0 deadline_shift_ns=0 lateness_ns=156900 expiry_after_rearm_ns=0 observation_ns=0 old_active=0 new_active=0 callback_refs=0 error=0
- `px1-timer-deadline-20261010a/summary.txt`: [    1.714726] PX1_DEADLINE index=2 policy=0 removed=0 overdue=0 observed_calls=0 repaired=0 old_calls=1 new_calls=0 bad_fields=0 cancel_ns=0 switch_ns=0 deadline_shift_ns=0 lateness_ns=36410 expiry_after_rearm_ns=0 observation_ns=0 old_active=0 new_active=0 callback_refs=0 error=0
- `px1-timer-deadline-20261010a/console.log.gz`: [   10.556513] busybox (75) used greatest stack depth: 13352 bytes left
- `px1-timer-deadline-20261010a:artifact-counts`: regular_files=6
- `px1-timer-deadline-20261010a:artifact-counts`: member_bytes=25836

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-timer-deadline-20261010a.001.csv](px1-timer-deadline-20261010a.001.csv).
