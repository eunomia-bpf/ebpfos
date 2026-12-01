# px1-futex-unmap-restart-20261010a

Recorded 2026-10-10 from `results/px1-futex-unmap-restart-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 65,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/futex-unmap-restart/README.md](../../../experiments/proto/archive/process-versions/futex-unmap-restart/README.md):

> **Raw:** compressed console/build/identity logs, commands and analysis.
> One exact stack-depth printk notice split record 29; analysis records its removal
> only from the parsing view. Raw unchanged. Results untracked; existing image
> read in place; temporary executable/initramfs removed. No whole-image batch ran.

Recorded command/input/tool observations:

- `px1-futex-unmap-restart-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-futex-unmap-restart-20261010a/summary.txt`: PX1_RESTART index=0 policy=0 user_attempts=1 pre_sleep=1 unmapped_seen=0 survived_unmap=0 same_address=0 replacement_value=0 stopped=1 post_call=219 wait_result=-1 wait_errno=110 reference_errno=110 elapsed_ns=200182870 reference_elapsed_ns=200170180 delta_ns=12690 stopped_ns=20122360 after_continue_ns=119483880 mutation_ns=0 final_wake=0 children_reaped=2 old_dereference=0 error=0
- `px1-futex-unmap-restart-20261010a/summary.txt`: PX1_RESTART index=1 policy=0 user_attempts=1 pre_sleep=1 unmapped_seen=0 survived_unmap=0 same_address=0 replacement_value=0 stopped=1 post_call=219 wait_result=-1 wait_errno=110 reference_errno=110 elapsed_ns=200133170 reference_elapsed_ns=200136540 delta_ns=-3370 stopped_ns=20299430 after_continue_ns=119471900 mutation_ns=0 final_wake=0 children_reaped=2 old_dereference=0 error=0
- `px1-futex-unmap-restart-20261010a/summary.txt`: PX1_RESTART index=2 policy=0 user_attempts=1 pre_sleep=1 unmapped_seen=0 survived_unmap=0 same_address=0 replacement_value=0 stopped=1 post_call=219 wait_result=-1 wait_errno=110 reference_errno=110 elapsed_ns=200248590 reference_elapsed_ns=200193810 delta_ns=54780 stopped_ns=20189940 after_continue_ns=119289610 mutation_ns=0 final_wake=0 children_reaped=2 old_dereference=0 error=0
- `px1-futex-unmap-restart-20261010a/analysis.json`: policy_metrics_ns.4.reference_elapsed_ns.max=200244270
- `px1-futex-unmap-restart-20261010a:artifact-counts`: regular_files=6
- `px1-futex-unmap-restart-20261010a:artifact-counts`: member_bytes=46019

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-futex-unmap-restart-20261010a.001.csv](px1-futex-unmap-restart-20261010a.001.csv).
