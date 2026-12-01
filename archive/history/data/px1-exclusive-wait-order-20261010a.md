# px1-exclusive-wait-order-20261010a

Recorded 2026-10-10 from `results/px1-exclusive-wait-order-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 40,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/exclusive-wait-order/README.md](../../../experiments/proto/archive/runtime/exclusive-wait-order/README.md):

> Raw console/build/identity logs, commands and analysis.
> Image read in place; temporary module/initramfs removed; no whole-image batch.
> Full record and command.
> Queue-order lesson.
> Preservation audit.

Recorded command/input/tool observations:

- `px1-exclusive-wait-order-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-exclusive-wait-order-20261010a/summary.txt`: [    1.118579] PX1_EXCLUSIVE index=0 policy=0 order0=0 order1=1 order2=2 winner=0 woken=1 old_first=1 new_first=0 consumed_first=1 total_consumed=3 queue_active=0 update_ns=0 wake_to_finish_ns=105730 error=0
- `px1-exclusive-wait-order-20261010a/summary.txt`: [    1.124526] PX1_EXCLUSIVE index=1 policy=0 order0=0 order1=1 order2=2 winner=0 woken=1 old_first=1 new_first=0 consumed_first=1 total_consumed=3 queue_active=0 update_ns=0 wake_to_finish_ns=56060 error=0
- `px1-exclusive-wait-order-20261010a/summary.txt`: [    1.130241] PX1_EXCLUSIVE index=2 policy=0 order0=0 order1=1 order2=2 winner=0 woken=1 old_first=1 new_first=0 consumed_first=1 total_consumed=3 queue_active=0 update_ns=0 wake_to_finish_ns=31480 error=0
- `px1-exclusive-wait-order-20261010a/console.log.gz`: [    1.260054] busybox (71) used greatest stack depth: 13800 bytes left
- `px1-exclusive-wait-order-20261010a:artifact-counts`: regular_files=6
- `px1-exclusive-wait-order-20261010a:artifact-counts`: member_bytes=16489

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-exclusive-wait-order-20261010a.001.csv](px1-exclusive-wait-order-20261010a.001.csv).
