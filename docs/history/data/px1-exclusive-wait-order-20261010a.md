# px1-exclusive-wait-order-20261010a

Recorded 2026-10-10 from `results/px1-exclusive-wait-order-20261010a`. Run date 2026-10-10 (name); lane PX1; stored allocation 40,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/exclusive-wait-order/README.md](../../../experiments/proto/exclusive-wait-order/README.md):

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
- `px1-exclusive-wait-order-20261010a/console.log.gz`: [    1.252270] PX1_EXCLUSIVE index=23 policy=2 order0=0 order1=1 order2=2 winner=0 woken=1 old_first=0 new_first=1 consumed_first=1 total_consumed=3 queue_active=0 update_ns=60 wake_to_finish_ns=53050 error=0
- `px1-exclusive-wait-order-20261010a/console.log.gz`: [    1.257334] PX1_RESULT cases=24 expected_cases=24 reordered_cases=8 queue_active=0 error=0
- `px1-exclusive-wait-order-20261010a/console.log.gz`: [    1.260054] busybox (71) used greatest stack depth: 13800 bytes left

The extract contains 855 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px1-exclusive-wait-order-20261010a.001.csv](px1-exclusive-wait-order-20261010a.001.csv).
