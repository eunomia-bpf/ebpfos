# px1-posix-timer-running-callback-20261010a

Recorded 2026-10-10 from `results/px1-posix-timer-running-callback-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 53,248 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/posix-timer-running-callback/README.md](../../../experiments/proto/archive/runtime/posix-timer-running-callback/README.md):

> Analysis and adjacent 32-row CSV (3,783
> bytes) cite the compressed raw run.
> Raw retained; existing image read in place; no whole-image batch or eBPF
> execution. This tests glibc's user callbacks, with no BTF migration, restart,
> unmapping or actual code reclamation.

Recorded command/input/tool observations:

- `px1-posix-timer-running-callback-20261010a/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-posix-timer-running-callback-20261010a/summary.txt`: PX1_RUNTIME glibc=2.39
- `px1-posix-timer-running-callback-20261010a/summary.txt`: PX1_THREAD index[    1.266712] probe (73) used greatest stack depth: 13568 bytes left
- `px1-posix-timer-running-callback-20261010a/summary.txt`: PX1_THREAD index=1 policy=0 old_tid=74 new_tid=0 initial_blocked=1 done_after_action=1 blocked_after_action=0 blocked_after_hold=0 old_before_version=1 old_after_version=1 old_before_tag=305397761 old_after_tag=305397761 old_entry_default=1 old_exit_default=1 new_before_version=0 new_after_version=0 new_before_tag=0 new_after_tag=0 overlap_blocked=0 new_complete_before_old=0 action_ns=2130 held_after_action_ns=0 exit_after_action_ns=0 release_to_finish_ns=0 release_to_exit_ns=0 new_setup_ns=0 new_exit_after_action_ns=0 old_thread_gone=1 new_thread_gone=0 error=0
- `px1-posix-timer-running-callback-20261010a/console.log.gz`: [    1.775642] probe (99) used greatest stack depth: 12984 bytes left
- `px1-posix-timer-running-callback-20261010a:artifact-counts`: regular_files=6
- `px1-posix-timer-running-callback-20261010a:artifact-counts`: member_bytes=33876

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-posix-timer-running-callback-20261010a.001.csv](px1-posix-timer-running-callback-20261010a.001.csv).
