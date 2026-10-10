# px1-pipe-views-20261010c.tar.gz

Recorded 2026-10-10 from `results/px1-pipe-views-20261010c.tar.gz`. Run date 2026-10-10 (name); lane PX1; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/object-pipe-views/README.md](../../../experiments/proto/object-pipe-views/README.md):

> **Raw.** `results/px1-pipe-views-20261010c/`: compressed console/build logs,
> commands and summary. `20261010b` preserves the initial module-reference
> warnings and unload Oops; `20261010a` preserves a build failure using removed
> `no_llseek` (correct source calls `nonseekable_open`).

Recorded command/input/tool observations:

- `px1-pipe-views-20261010c/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-pipe-views-20261010c/summary.txt`: PX1_PROCESS creator_view=2 iterations=10000 elapsed_ns=15456660 bad=0
- `px1-pipe-views-20261010c/summary.txt`: PX1_PROCESS creator_view=1 iterations=10000 elapsed_ns=26715430 bad=0
- `px1-pipe-views-20261010c/summary.txt`: PX1_CLIENT overlap_ns=9024480 inherited_object_view=1 task_view_after_change=2 bad=0
- `px1-pipe-views-20261010c/console.log.gz`: [    2.441145] busybox (71) used greatest stack depth: 13808 bytes left
- `px1-pipe-views-20261010c/console.log.gz`: [    2.490528] busybox (72) used greatest stack depth: 13352 bytes left
- `px1-pipe-views-20261010c/console.log.gz`: [    2.548436] PX1_RESULT ring_ops=20002 linear_ops=20000 wrong_layout=0 live_objects=0 ring_size=4136 linear_size=4136

The extract contains 82 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px1-pipe-views-20261010c.tar.gz.001.csv](px1-pipe-views-20261010c.tar.gz.001.csv).
