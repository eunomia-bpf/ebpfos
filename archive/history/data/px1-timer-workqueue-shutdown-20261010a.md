# px1-timer-workqueue-shutdown-20261010a

Recorded 2026-10-10 from `results/px1-timer-workqueue-shutdown-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/timer-workqueue-shutdown/README.md](../../../experiments/proto/archive/runtime/timer-workqueue-shutdown/README.md):

> Analysis, 24-row key data,
> lesson.
> Raw: `results/px1-timer-workqueue-shutdown-20261010a/`,
> retained compressed and untracked. The existing image was read in place;
> temporary module and initramfs files were removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-timer-workqueue-shutdown-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-timer-workqueue-shutdown-20261010a/summary.txt`: [    7.806281] PX1_ROW index=0 policy=0 queued=1 shutdown=0 tag=1450704896 queue_rc=1 api_rc=0 api_ns=190 pending_after=1 active_after=0 entries_after=0 timer_after=0 fn_after=1 before_tag=1450704896 after_tag=1450704896 rearm_rc=0 rearm_pending=1 finish_after_api_ns=10976770 drain_ns=11042820 future=1 future_tag=1450704896 observe_ns=107883770 final_timers=2 final_work=1 final_active=0 final_pending=0 final_fn=0
- `px1-timer-workqueue-shutdown-20261010a/summary.txt`: [    7.950381] PX1_ROW index=1 policy=0 queued=1 shutdown=0 tag=1450704897 queue_rc=1 api_rc=0 api_ns=90 pending_after=1 active_after=0 entries_after=0 timer_after=0 fn_after=1 before_tag=1450704897 after_tag=1450704897 rearm_rc=0 rearm_pending=1 finish_after_api_ns=14362710 drain_ns=14421310 future=1 future_tag=1450704897 observe_ns=104894810 final_timers=2 final_work=1 final_active=0 final_pending=0 final_fn=0
- `px1-timer-workqueue-shutdown-20261010a/summary.txt`: [    8.094686] PX1_ROW index=2 policy=0 queued=1 shutdown=0 tag=1450704898 queue_rc=1 api_rc=0 api_ns=80 pending_after=1 active_after=0 entries_after=0 timer_after=0 fn_after=1 before_tag=1450704898 after_tag=1450704898 rearm_rc=0 rearm_pending=1 finish_after_api_ns=11196270 drain_ns=11274140 future=1 future_tag=1450704898 observe_ns=102328390 final_timers=2 final_work=1 final_active=0 final_pending=0 final_fn=0
- `px1-timer-workqueue-shutdown-20261010a/console.log.gz`: [   11.877643] busybox (73) used greatest stack depth: 13800 bytes left
- `px1-timer-workqueue-shutdown-20261010a:artifact-counts`: regular_files=6
- `px1-timer-workqueue-shutdown-20261010a:artifact-counts`: member_bytes=21733

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-timer-workqueue-shutdown-20261010a.001.csv](px1-timer-workqueue-shutdown-20261010a.001.csv).
