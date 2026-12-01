# px1-futex-unmapped-waiter-20261010a

Recorded 2026-10-10 from `results/px1-futex-unmapped-waiter-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 69,632 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/futex-unmapped-waiter/README.md](../../../experiments/proto/archive/process-versions/futex-unmapped-waiter/README.md):

> Compressed raw logs, commands and analysis.
> Four exact printk notices split records 19, 23, 24; analysis records their
> removal only from its parsing view, including shutdown notices. Raw unchanged,
> untracked; image read in place; temporary executable/initramfs removed; no batch.
> Full report/reproduction.
> Preservation audit.

Recorded command/input/tool observations:

- `px1-futex-unmapped-waiter-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-futex-unmapped-waiter-20261010a/summary.txt`: PX1_UNMAP index=0 policy=0 same_address=0 sleeping=1 wchan=futex_do_wait survived_unmap=0 old_first=0 new_blocked_ready=0 first_wake=1 second_wake=0 old_result=0 old_errno=0 old_dereference=0 new_value=8 reference_value=8 unmap_ns=0 remap_ns=0 unmapped_hold_ns=0 drain_ns=72330 first_wake_ns=22330 stranded_ns=0 completion_ns=42020 reference_ns=55530 live_waiters=0 live_mappings=0 error=0
- `px1-futex-unmapped-waiter-20261010a/summary.txt`: PX1_UNMAP index=1 policy=0 same_address=0 sleeping=1 wchan=futex_do_wait survived_unmap=0 old_first=0 new_blocked_ready=0 first_wake=1 second_wake=0 old_result=0 old_errno=0 old_dereference=0 new_value=8 reference_value=8 unmap_ns=0 remap_ns=0 unmapped_hold_ns=0 drain_ns=82230 first_wake_ns=21290 stranded_ns=0 completion_ns=46280 reference_ns=56570 live_waiters=0 live_mappings=0 error=0
- `px1-futex-unmapped-waiter-20261010a/summary.txt`: PX1_UNMAP index=2 policy=0 same_address=0 sleeping=1 wchan=futex_do_wait survived_unmap=0 old_first=0 new_blocked_ready=0 first_wake=1 second_wake=0 old_result=0 old_errno=0 old_dereference=0 new_value=8 reference_value=8 unmap_ns=0 remap_ns=0 unmapped_hold_ns=0 drain_ns=100310 first_wake_ns=20820 stranded_ns=0 completion_ns=40240 reference_ns=54460 live_waiters=0 live_mappings=0 error=0
- `px1-futex-unmapped-waiter-20261010a/analysis.json`: records[31].error=0
- `px1-futex-unmapped-waiter-20261010a:artifact-counts`: regular_files=6
- `px1-futex-unmapped-waiter-20261010a:artifact-counts`: member_bytes=48627

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-futex-unmapped-waiter-20261010a.001.csv](px1-futex-unmapped-waiter-20261010a.001.csv).
