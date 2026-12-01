# px1-work-callback-identity-20261010a

Recorded 2026-10-10 from `results/px1-work-callback-identity-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/work-callback-identity/README.md](../../../experiments/proto/archive/runtime/work-callback-identity/README.md):

> Analysis, 18-row CSV,
> lesson.
> Raw: `results/px1-work-callback-identity-20261010a/`,
> retained compressed and untracked. The existing image was read in place;
> temporary builds were removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-work-callback-identity-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-work-callback-identity-20261010a/summary.txt`: [    2.062736] PX1_ROW index=0 policy=0 tag=2882338816 initial_busy=2 witness_pid=12 witness_active=1 drain_rc=-1 drain_ns=0 bind_ns=180 after_bind_busy=0 before_new_active=1 queued=1 observed_held=1 observe_ns=0 held_entries=2 held_active=1 early_rc=0 early_ns=950 early_active=1 final_join_ns=256480 old_pid=40 new_pid=12 new_saw_other=1 peak=2 new_vs_old_finish_ns=-382230 old_before=1 old_after=1 new_before=2 new_after=2 old_tag_before=2882338816 old_tag_after=2882338816 new_tag_before=2882338816 new_tag_after=2882338816 final_entries=2 final_active=0 final_pending=0 final_timer=0
- `px1-work-callback-identity-20261010a/summary.txt`: [    2.078469] PX1_ROW index=1 policy=0 tag=2882338817 initial_busy=2 witness_pid=12 witness_active=1 drain_rc=-1 drain_ns=0 bind_ns=60 after_bind_busy=0 before_new_active=1 queued=1 observed_held=1 observe_ns=0 held_entries=2 held_active=1 early_rc=0 early_ns=710 early_active=1 final_join_ns=464840 old_pid=40 new_pid=12 new_saw_other=1 peak=2 new_vs_old_finish_ns=-275440 old_before=1 old_after=1 new_before=2 new_after=2 old_tag_before=2882338817 old_tag_after=2882338817 new_tag_before=2882338817 new_tag_after=2882338817 final_entries=2 final_active=0 final_pending=0 final_timer=0
- `px1-work-callback-identity-20261010a/summary.txt`: [    2.095219] PX1_ROW index=2 policy=0 tag=2882338818 initial_busy=2 witness_pid=12 witness_active=1 drain_rc=-1 drain_ns=0 bind_ns=50 after_bind_busy=0 before_new_active=1 queued=1 observed_held=1 observe_ns=0 held_entries=2 held_active=1 early_rc=0 early_ns=1060 early_active=1 final_join_ns=621090 old_pid=40 new_pid=12 new_saw_other=1 peak=2 new_vs_old_finish_ns=-897990 old_before=1 old_after=1 new_before=2 new_after=2 old_tag_before=2882338818 old_tag_after=2882338818 new_tag_before=2882338818 new_tag_after=2882338818 final_entries=2 final_active=0 final_pending=0 final_timer=0
- `px1-work-callback-identity-20261010a/console.log.gz`: [    2.625600] busybox (72) used greatest stack depth: 13800 bytes left
- `px1-work-callback-identity-20261010a:artifact-counts`: regular_files=6
- `px1-work-callback-identity-20261010a:artifact-counts`: member_bytes=22268

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-work-callback-identity-20261010a.001.csv](px1-work-callback-identity-20261010a.001.csv).
