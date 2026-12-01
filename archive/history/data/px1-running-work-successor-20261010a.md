# px1-running-work-successor-20261010a

Recorded 2026-10-10 from `results/px1-running-work-successor-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 57,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/running-work-successor/README.md](../../../experiments/proto/archive/runtime/running-work-successor/README.md):

> Analysis, 36-row CSV,
> lesson.
> Raw: `results/px1-running-work-successor-20261010a/`,
> retained compressed and untracked. The existing image was read in place;
> temporary builds were removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-running-work-successor-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-running-work-successor-20261010a/summary.txt`: [    3.174081] PX1_ROW index=0 policy=0 tag=2596012032 first_delay=0 second=0 second_delay=0 initial_pending=0 initial_busy=2 first_rc=0 first_ns=27920 second_rc=-1 second_ns=0 after_pending=1 after_timer=0 timer_wait_ns=40 witness_pid=12 witness_entries=1 witness_active=1 held_pending=1 held_timer=0 held_busy=3 held_entries=1 held_active=1 hold_ns=488220 release_ns=260670 first_pid=55 successor_pid=55 successor_gap_ns=850 first_before=2596012032 first_after=2596012032 second_before=2596012032 second_after=2596012032 peak=1 final_entries=2 final_pending=0 final_timer=0 final_active=0 cleanup_rc=0
- `px1-running-work-successor-20261010a/summary.txt`: [    3.190227] PX1_ROW index=1 policy=0 tag=2596012033 first_delay=0 second=0 second_delay=0 initial_pending=0 initial_busy=2 first_rc=0 first_ns=22820 second_rc=-1 second_ns=0 after_pending=1 after_timer=0 timer_wait_ns=40 witness_pid=12 witness_entries=1 witness_active=1 held_pending=1 held_timer=0 held_busy=3 held_entries=1 held_active=1 hold_ns=444820 release_ns=91750 first_pid=55 successor_pid=55 successor_gap_ns=850 first_before=2596012033 first_after=2596012033 second_before=2596012033 second_after=2596012033 peak=1 final_entries=2 final_pending=0 final_timer=0 final_active=0 cleanup_rc=0
- `px1-running-work-successor-20261010a/summary.txt`: [    3.205625] PX1_ROW index=2 policy=0 tag=2596012034 first_delay=0 second=0 second_delay=0 initial_pending=0 initial_busy=2 first_rc=0 first_ns=28690 second_rc=-1 second_ns=0 after_pending=1 after_timer=0 timer_wait_ns=40 witness_pid=12 witness_entries=1 witness_active=1 held_pending=1 held_timer=0 held_busy=3 held_entries=1 held_active=1 hold_ns=200640 release_ns=340560 first_pid=55 successor_pid=55 successor_gap_ns=640 first_before=2596012034 first_after=2596012034 second_before=2596012034 second_after=2596012034 peak=1 final_entries=2 final_pending=0 final_timer=0 final_active=0 cleanup_rc=0
- `px1-running-work-successor-20261010a/console.log.gz`: [    4.699269] busybox (71) used greatest stack depth: 13800 bytes left
- `px1-running-work-successor-20261010a:artifact-counts`: regular_files=6
- `px1-running-work-successor-20261010a:artifact-counts`: member_bytes=34864

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-running-work-successor-20261010a.001.csv](px1-running-work-successor-20261010a.001.csv).
