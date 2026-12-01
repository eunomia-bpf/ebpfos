# px1-kernel-timer-shutdown-20261010a

Recorded 2026-10-10 from `results/px1-kernel-timer-shutdown-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 53,248 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/kernel-timer-shutdown/README.md](../../../experiments/proto/archive/runtime/kernel-timer-shutdown/README.md):

> Analysis cites
> the retained compressed raw run.
> Adjacent 24-row CSV is 3,037 bytes. No serial repairs.
> Existing image read in place; final shutdown and worker cleanup checked.
> No whole-image batch, eBPF execution, migration or actual code reclamation.

Recorded command/input/tool observations:

- `px1-kernel-timer-shutdown-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-kernel-timer-shutdown-20261010a/summary.txt`: [    2.836207] PX1_SHUTDOWN index=0 policy=0 api_rc=0 callback_cpu=0 active_after_api=1 pending_after_api=0 function_after_api=1 api_returned_at_release=1 callback_function_at_release=1 callback_rearm_rc=0 callback_pending_after_rearm=1 active_before_late_arm=0 late_rearm_rc=1 pending_after_late_arm=1 function_after_late_arm=1 future_callbacks=1 first_before_tag=305397760 first_after_tag=305397760 future_tag=305397760 callback_hold_ns=13026710 api_ns=100 callback_finish_after_api_ns=12776340 producer_arm_ns=310 observation_ns=201706900 final_entries=2 final_active=0 final_pending=0 final_function=0 error=0
- `px1-kernel-timer-shutdown-20261010a/summary.txt`: [    3.100562] PX1_SHUTDOWN index=1 policy=0 api_rc=0 callback_cpu=0 active_after_api=1 pending_after_api=0 function_after_api=1 api_returned_at_release=1 callback_function_at_release=1 callback_rearm_rc=0 callback_pending_after_rearm=1 active_before_late_arm=0 late_rearm_rc=1 pending_after_late_arm=1 function_after_late_arm=1 future_callbacks=1 first_before_tag=305397761 first_after_tag=305397761 future_tag=305397761 callback_hold_ns=20267010 api_ns=110 callback_finish_after_api_ns=19939770 producer_arm_ns=130 observation_ns=202975810 final_entries=2 final_active=0 final_pending=0 final_function=0 error=0
- `px1-kernel-timer-shutdown-20261010a/summary.txt`: [    3.372072] PX1_SHUTDOWN index=2 policy=0 api_rc=0 callback_cpu=0 active_after_api=1 pending_after_api=0 function_after_api=1 api_returned_at_release=1 callback_function_at_release=1 callback_rearm_rc=0 callback_pending_after_rearm=1 active_before_late_arm=0 late_rearm_rc=1 pending_after_late_arm=1 function_after_late_arm=1 future_callbacks=1 first_before_tag=305397762 first_after_tag=305397762 future_tag=305397762 callback_hold_ns=22885500 api_ns=100 callback_finish_after_api_ns=22618340 producer_arm_ns=500 observation_ns=206712430 final_entries=2 final_active=0 final_pending=0 final_function=0 error=0
- `px1-kernel-timer-shutdown-20261010a/console.log.gz`: [    9.686181] busybox (71) used greatest stack depth: 13800 bytes left
- `px1-kernel-timer-shutdown-20261010a:artifact-counts`: regular_files=6
- `px1-kernel-timer-shutdown-20261010a:artifact-counts`: member_bytes=31325

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-kernel-timer-shutdown-20261010a.001.csv](px1-kernel-timer-shutdown-20261010a.001.csv).
