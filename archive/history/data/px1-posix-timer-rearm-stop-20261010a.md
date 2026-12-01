# px1-posix-timer-rearm-stop-20261010a

Recorded 2026-10-10 from `results/px1-posix-timer-rearm-stop-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 57,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/posix-timer-rearm-stop/README.md](../../../experiments/proto/archive/runtime/posix-timer-rearm-stop/README.md):

> Analysis cites
> the compressed raw run.
> The adjacent 30-row CSV is 3,831 bytes. No serial
> repairs were needed. Raw retained; existing image read in place; no
> whole-image batch, eBPF execution, BTF migration or code reclamation.
> The stop action is disarming a valid timer, not deleting a handle and then
> using it. Absence of a second callback is a bounded observation.

Recorded command/input/tool observations:

- `px1-posix-timer-rearm-stop-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-posix-timer-rearm-stop-20261010a/summary.txt`: PX1_RUNTIME glibc=2.39
- `px1-posix-timer-rearm-stop-20261010a/summary.txt`: PX1_REARM index=0 policy=0 first_tid=74 second_tid=75 initial_blocked=1 blocked_after_action=1 checked_allow=1 stop_after_gate=0 attempted=1 skipped=0 rearm_rc=0 rearm_errno=0 entered=2 completed=2 retained=2 exited=2 first_before_tag=305397760 first_after_tag=305397760 second_before_tag=305397760 second_after_tag=305397760 after_action_remaining_ns=0 after_first_remaining_ns=197932200 after_window_remaining_ns=0 action_ns=2320 rearm_ns=2440 first_exit_after_action_ns=7293900 observation_ns=250213980 stop_tid=0 stop_contended=0 stop_wait_ns=0 timer_deleted=1 error=0
- `px1-posix-timer-rearm-stop-20261010a/summary.txt`: PX1_REARM index=1 policy=0 first_tid=76 second_tid=77 initial_blocked=1 blocked_after_action=1 checked_allow=1 stop_after_gate=0 attempted=1 skipped=0 rearm_rc=0 rearm_errno=0 entered=2 completed=2 retained=2 exited=2 first_before_tag=305397761 first_after_tag=305397761 second_before_tag=305397761 second_after_tag=305397761 after_action_remaining_ns=0 after_first_remaining_ns=199770550 after_window_remaining_ns=0 action_ns=960 rearm_ns=2720 first_exit_after_action_ns=7054800 observation_ns=250208080 stop_tid=0 stop_contended=0 stop_wait_ns=0 timer_deleted=1 error=0
- `px1-posix-timer-rearm-stop-20261010a/console.log.gz`: PX1_RESULT cases=30 entries=42 completions=42 timers_deleted=30 error=0
- `px1-posix-timer-rearm-stop-20261010a:artifact-counts`: regular_files=6
- `px1-posix-timer-rearm-stop-20261010a:artifact-counts`: member_bytes=33690

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-posix-timer-rearm-stop-20261010a.001.csv](px1-posix-timer-rearm-stop-20261010a.001.csv).
