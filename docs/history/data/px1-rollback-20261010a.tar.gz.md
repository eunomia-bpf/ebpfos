# px1-rollback-20261010a.tar.gz

Recorded 2026-10-10 from `results/px1-rollback-20261010a.tar.gz`. Run date 2026-10-10 (name); lane PX1; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/migration-rollback/README.md](../../../experiments/proto/migration-rollback/README.md):

> **What it teaches.** Failure before publication can be harmless if migration
> only changes unpublished state. In-place writes need an undo mechanism.
> Reader-favoring access locks can delay migration much longer than copying.
> This covers local objects and one binding. External effects, changed object
> addresses/interior pointers, post-publication rollback and allocation
> failure are not tested. No eBPF or verified-migration claim.
>
> **Raw.** `results/px1-rollback-20261010a/`: compressed console/build logs,
> commands and summary.
>
> ```sh
> python3 experiments/proto/rcu-function-switch/run.py \
>   --probe experiments/proto/migration-rollback --native --btf \
>   --out results/px1-rollback-new
> ```

Recorded command/input/tool observations:

- `px1-rollback-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-rollback-20261010a/summary.txt`: PX1_ROLLBACK fail_at=0 staged=0 acquire_ns=59005240 pause_ns=1153250 changed_old_objects=0 old_binding=1
- `px1-rollback-20261010a/summary.txt`: PX1_ROLLBACK fail_at=1 staged=1 acquire_ns=7553700 pause_ns=805810 changed_old_objects=0 old_binding=1
- `px1-rollback-20261010a/summary.txt`: PX1_ROLLBACK fail_at=33333 staged=33333 acquire_ns=29852970 pause_ns=2061800 changed_old_objects=0 old_binding=1
- `px1-rollback-20261010a/console.log.gz`: [    2.652155] busybox (69) used greatest stack depth: 13848 bytes left
- `px1-rollback-20261010a/console.log.gz`: [    3.448064] probe (73) used greatest stack depth: 13352 bytes left
- `px1-rollback-20261010a/console.log.gz`: PX1_RESULT failures=4 bad=0 old_calls_after=17689313 inplace_changed_objects=33333 shadow_bytes=3200000

The extract contains 100 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px1-rollback-20261010a.tar.gz.001.csv](px1-rollback-20261010a.tar.gz.001.csv).
