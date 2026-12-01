# px1-futex-signal-restart-20261010a

Recorded 2026-10-10 from `results/px1-futex-signal-restart-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/futex-signal-restart/README.md](../../../experiments/proto/archive/process-versions/futex-signal-restart/README.md):

> Compressed raw includes logs/identity/commands/analysis. Image read in place; temporary executable/initramfs removed; no full batch. Full report/reproduction/next question. Preservation audit.

Recorded command/input/tool observations:

- `px1-futex-signal-restart-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-futex-signal-restart-20261010a/summary.txt`: PX1_SIGNAL index=0 policy=0 initial_move=1 first_errno=110 final_errno=110 signal_seen=0 resumed_syscall=219 old_probe=1 new_probe=-1 values_retained=1 requeue_ns=558040 signal_after_ns=80323250 stopped_ns=21550840 probe_ns=6780 first_elapsed_ns=200167060 elapsed_ns=200168830 reference_elapsed_ns=200285400 deadline_delta_ns=-116570 children_reaped=2 final_waiters=0 error=0
- `px1-futex-signal-restart-20261010a/summary.txt`: PX1_SIGNAL index=1 policy=0 initial_move=1 first_errno=110 final_errno=110 signal_seen=0 resumed_syscall=219 old_probe=1 new_probe=-1 values_retained=1 requeue_ns=3320 signal_after_ns=80270720 stopped_ns=20349230 probe_ns=7740 first_elapsed_ns=200156200 elapsed_ns=200157720 reference_elapsed_ns=200157260 deadline_delta_ns=460 children_reaped=2 final_waiters=0 error=0
- `px1-futex-signal-restart-20261010a/summary.txt`: PX1_SIGNAL index=2 policy=0 initial_move=1 first_errno=110 final_errno=110 signal_seen=0 resumed_syscall=219 old_probe=1 new_probe=-1 values_retained=1 requeue_ns=111110 signal_after_ns=80161860 stopped_ns=20347880 probe_ns=6410 first_elapsed_ns=200252790 elapsed_ns=200253460 reference_elapsed_ns=200247830 deadline_delta_ns=5630 children_reaped=2 final_waiters=0 error=0
- `px1-futex-signal-restart-20261010a/analysis.json`: policies.3.reference_elapsed_ns.max=200362980
- `px1-futex-signal-restart-20261010a:artifact-counts`: regular_files=6
- `px1-futex-signal-restart-20261010a:artifact-counts`: member_bytes=27577

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-futex-signal-restart-20261010a.001.csv](px1-futex-signal-restart-20261010a.001.csv).
