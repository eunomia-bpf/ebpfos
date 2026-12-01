# px1-delayed-work-modify-20261010a

Recorded 2026-10-10 from `results/px1-delayed-work-modify-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 57,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/delayed-work-modify/README.md](../../../experiments/proto/archive/runtime/delayed-work-modify/README.md):

> Analysis, 48-row CSV,
> lesson.
> Raw: `results/px1-delayed-work-modify-20261010a/`,
> retained compressed and untracked. The existing image was read in place;
> temporary module/initramfs files were removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-delayed-work-modify-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-delayed-work-modify-20261010a/summary.txt`: [    1.703379] PX1_ROW index=0 policy=0 state=0 zero=1 tag=2309685248 delay_jiffies=0 remove_rc=-1 pending_before=0 timer_before=0 remaining_before=-1 modify_rc=0 modify_ns=2880 pending_after=1 timer_after=0 remaining_after=-1 entries_after=0 observed=1 observe_ns=77520 before_resume=1 enable_rc=-1 resume_rc=-1 resumed=0 resume_ns=0 callback_delay_ns=102360 seen_tag=2309685248 final_entries=1 final_pending=0 final_timer=0 cleanup_rc=0
- `px1-delayed-work-modify-20261010a/summary.txt`: [    1.715348] PX1_ROW index=1 policy=0 state=0 zero=1 tag=2309685249 delay_jiffies=0 remove_rc=-1 pending_before=0 timer_before=0 remaining_before=-1 modify_rc=0 modify_ns=2420 pending_after=1 timer_after=0 remaining_after=-1 entries_after=0 observed=1 observe_ns=51860 before_resume=1 enable_rc=-1 resume_rc=-1 resumed=0 resume_ns=0 callback_delay_ns=90570 seen_tag=2309685249 final_entries=1 final_pending=0 final_timer=0 cleanup_rc=0
- `px1-delayed-work-modify-20261010a/summary.txt`: [    1.726487] PX1_ROW index=2 policy=0 state=0 zero=1 tag=2309685250 delay_jiffies=0 remove_rc=-1 pending_before=0 timer_before=0 remaining_before=-1 modify_rc=0 modify_ns=1050 pending_after=1 timer_after=0 remaining_after=-1 entries_after=0 observed=1 observe_ns=33270 before_resume=1 enable_rc=-1 resume_rc=-1 resumed=0 resume_ns=0 callback_delay_ns=64080 seen_tag=2309685250 final_entries=1 final_pending=0 final_timer=0 cleanup_rc=0
- `px1-delayed-work-modify-20261010a/console.log.gz`: [    4.659497] PX1_RESULT cases=48 status=pass
- `px1-delayed-work-modify-20261010a:artifact-counts`: regular_files=6
- `px1-delayed-work-modify-20261010a:artifact-counts`: member_bytes=33993

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-delayed-work-modify-20261010a.001.csv](px1-delayed-work-modify-20261010a.001.csv).
