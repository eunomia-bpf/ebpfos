# px1-posix-timer-pending-20261010a

Recorded 2026-10-10 from `results/px1-posix-timer-pending-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 53,248 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/posix-timer-pending/README.md](../../../experiments/proto/archive/runtime/posix-timer-pending/README.md):

> Committed analysis cites
> the compressed raw run
> and explains three exact serial repairs. Its adjacent
> CSV extract contains every case's counts and timings
> (3,224 bytes). Raw logs remain retained; image read in place; no whole-image
> batch, eBPF admission, BTF migration or code/storage reclamation.

Recorded command/input/tool observations:

- `px1-posix-timer-pending-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-posix-timer-pending-20261010a/summary.txt`: PX1_POSIX index=0 policy=0 signal=38 old_tag=305397760 new_tag=591724544 pending_before=1 ready_before=1 pending_after_action=1 ready_after_action=1 old_delivered=1 new_delivered=0 first_tag=305397760 first_code=-2 first_error=0 action_ns=0 new_setup_ns=0 read_ns=3430 reference_read_ns=500 reference_delivered=1 timers_deleted=2 live_timers=0 live_fds=0 pending_after_drain=0 ready_after_drain=0 error=0
- `px1-posix-timer-pending-20261010a/summary.txt`: PX1_POSIX index=1 policy=0 signal=38 old_tag=305397761 new_tag=591724545 pending_before=1 ready_before=1 pending_after_action=1 ready_after_action=1 old_delivered=1 new_delivered=0 first_tag=305397761 first_code=-2 first_error=0 action_ns=0 new_setup_ns=0 read_ns=890 reference_read_ns=460 reference_delivered=1 timers_deleted=2 live_timers=0 live_fds=0 pending_after_drain=0 ready_after_drain=0 error=0
- `px1-posix-timer-pending-20261010a/summary.txt`: PX1_POSIX index=2 policy=0 signal=38 old_tag=305397762 new_tag=591724546 pending_before=1 ready_before=1 pending_after_action=1 ready_after_action=1 old_delivered=1 new_delivered=0 first_tag=305397762 first_code=-2 first_error=0 action_ns=0 new_setup_ns=0 read_ns=830 reference_read_ns=420 reference_delivered=1 timers_deleted=2 live_timers=0 live_fds=0 pending_after_drain=0 ready_after_drain=0 error=0
- `px1-posix-timer-pending-20261010a/csv-crlf-check.log.gz`: +index,policy,signal,old_tag,new_tag,pending_before,ready_before,pending_after_action,ready_after_action,old_delivered,new_delivered,first_tag,first_code,first_error,action_ns,new_setup_ns,read_ns,reference_read_ns,reference_delivered,timers_deleted,live_timers,live_fds,pending_after_drain,ready_after_drain,error
- `px1-posix-timer-pending-20261010a:artifact-counts`: regular_files=7
- `px1-posix-timer-pending-20261010a:artifact-counts`: member_bytes=30239

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-posix-timer-pending-20261010a.001.csv](px1-posix-timer-pending-20261010a.001.csv).
