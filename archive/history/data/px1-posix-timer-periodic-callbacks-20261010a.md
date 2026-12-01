# px1-posix-timer-periodic-callbacks-20261010a

Recorded 2026-10-10 from `results/px1-posix-timer-periodic-callbacks-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 61,440 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/posix-timer-periodic-callbacks/README.md](../../../experiments/proto/archive/runtime/posix-timer-periodic-callbacks/README.md):

> Analysis cites
> the compressed raw run.
> Adjacent CSV extracts contain 24 cases (1,852 bytes)
> and 60 invocations (3,998 bytes). No serial repairs were
> needed. Raw retained; existing image read in place; no whole-image batch,
> eBPF admission, migration, restart or code reclamation.

Recorded command/input/tool observations:

- `px1-posix-timer-periodic-callbacks-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-posix-timer-periodic-callbacks-20261010a/summary.txt`: PX1_RUNTIME glibc=2.39
- `px1-posix-timer-periodic-callbacks-20261010a/summary.txt`: PX1_CALLBACK index=0 slot=0 tid=73 before_version=1 after_version=1 before_tag=305397760 after_tag=305397760 entered_after_action=0 done=1 thread_gone=1 entry_after_action_ns=-875740 finish_after_action_ns=5184380 exit_after_action_ns=6648360
- `px1-posix-timer-periodic-callbacks-20261010a/summary.txt`: PX1_PERIODIC index=0 policy=0 target=1 initial_count=1 action_count=1 held_count=1 final_count=1 completed=1 retained=1 blocked_after_action=1 blocked_after_hold=1 remaining_after_one=0 entered_after_action=0 setup_ns=350640 action_ns=4750 hold_ns=5136250 first_release_to_exit_ns=0 release_to_last_exit_ns=1511940 action_to_last_exit_ns=6648360 error=0
- `px1-posix-timer-periodic-callbacks-20261010a/analysis.json`: by_policy.3.counts[5]=3
- `px1-posix-timer-periodic-callbacks-20261010a:artifact-counts`: regular_files=6
- `px1-posix-timer-periodic-callbacks-20261010a:artifact-counts`: member_bytes=40827

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-posix-timer-periodic-callbacks-20261010a.001.csv](px1-posix-timer-periodic-callbacks-20261010a.001.csv).
