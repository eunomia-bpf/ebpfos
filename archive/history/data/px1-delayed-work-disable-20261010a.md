# px1-delayed-work-disable-20261010a

Recorded 2026-10-10 from `results/px1-delayed-work-disable-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 53,248 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/delayed-work-disable/README.md](../../../experiments/proto/archive/runtime/delayed-work-disable/README.md):

> Analysis, 36-row CSV,
> lesson.
> Raw: `results/px1-delayed-work-disable-20261010a/`,
> retained compressed and untracked. The existing image was read in place;
> temporary module/initramfs files were removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-delayed-work-disable-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-delayed-work-disable-20261010a/summary.txt`: [    1.976367] PX1_ROW index=0 policy=0 running=0 mode=0 tag=2023358464 api_rc=1 api_ns=1340 second_rc=-1 nested_cancel_rc=-1 pending_after=0 active_after=0 entries_after=0 late_rc=1 late_ns=750 late_pending=1 late_observed=1 observe_ns=50336500 after_late_entries=1 first_enable=-1 partial_rc=-1 final_enable=-1 resume_rc=-1 resumed=0 resume_ns=0 final_entries=1 first_before=2023358464 first_after=2023358464 last_before=2023358464 last_after=2023358464 final_pending=0 final_timer=0 final_active=0 cleanup_rc=0
- `px1-delayed-work-disable-20261010a/summary.txt`: [    2.038380] PX1_ROW index=1 policy=0 running=0 mode=0 tag=2023358465 api_rc=1 api_ns=670 second_rc=-1 nested_cancel_rc=-1 pending_after=0 active_after=0 entries_after=0 late_rc=1 late_ns=1410 late_pending=1 late_observed=1 observe_ns=50939420 after_late_entries=1 first_enable=-1 partial_rc=-1 final_enable=-1 resume_rc=-1 resumed=0 resume_ns=0 final_entries=1 first_before=2023358465 first_after=2023358465 last_before=2023358465 last_after=2023358465 final_pending=0 final_timer=0 final_active=0 cleanup_rc=0
- `px1-delayed-work-disable-20261010a/summary.txt`: [    2.100410] PX1_ROW index=2 policy=0 running=0 mode=0 tag=2023358466 api_rc=1 api_ns=670 second_rc=-1 nested_cancel_rc=-1 pending_after=0 active_after=0 entries_after=0 late_rc=1 late_ns=2680 late_pending=1 late_observed=1 observe_ns=51016730 after_late_entries=1 first_enable=-1 partial_rc=-1 final_enable=-1 resume_rc=-1 resumed=0 resume_ns=0 final_entries=1 first_before=2023358466 first_after=2023358466 last_before=2023358466 last_after=2023358466 final_pending=0 final_timer=0 final_active=0 cleanup_rc=0
- `px1-delayed-work-disable-20261010a/console.log.gz`: [    6.744614] busybox (71) used greatest stack depth: 13800 bytes left
- `px1-delayed-work-disable-20261010a:artifact-counts`: regular_files=6
- `px1-delayed-work-disable-20261010a:artifact-counts`: member_bytes=31325

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-delayed-work-disable-20261010a.001.csv](px1-delayed-work-disable-20261010a.001.csv).
