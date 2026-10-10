# px1-btf-migration-20261010a.tar.gz

Recorded 2026-10-10 from `results/px1-btf-migration-20261010a.tar.gz`. Run date 2026-10-10 (name); lane PX1; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/btf-layout-migration/README.md](../../../experiments/proto/btf-layout-migration/README.md):

> **What it teaches.** Quiescence can cost more than copying all objects.
> Member names and integer metadata suffice for this reorder/add/remove/widen
> case, including negative signed values. The object registry, publication
> lock, zero default and shadow allocation are explicit prototype choices.
> BTF does not establish object reachability or semantic defaults/renames.
> The object addresses change; outstanding pointers and embedded objects are
> not tested. This is a bounded native result, not a verified migration or an
> eBPF kernel result.
>
> **Raw.** `results/px1-btf-migration-20261010a/`: compressed console/build logs,
> command list and summary. Existing kernel image was read in place.
>
> ```sh
> python3 experiments/proto/rcu-function-switch/run.py \
>   --probe experiments/proto/btf-layout-migration --native --btf \
>   --out results/px1-btf-migration-new
> ```

Recorded command/input/tool observations:

- `px1-btf-migration-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-btf-migration-20261010a/summary.txt`: PX1_FIELD name=flags from=16 to=0 bytes=4->8 signed=0
- `px1-btf-migration-20261010a/summary.txt`: PX1_FIELD name=balance from=12 to=8 bytes=4->8 signed=1
- `px1-btf-migration-20261010a/summary.txt`: PX1_FIELD name=id from=8 to=16 bytes=4->4 signed=0
- `px1-btf-migration-20261010a/console.log.gz`: [    2.938061] busybox (70) used greatest stack depth: 13808 bytes left
- `px1-btf-migration-20261010a/console.log.gz`: PX1_RESULT objects=100000 retained_fields=4 old_size=32 new_size=32 updates=4905048 acquire_ns=45051190 migrate_ns=4080990 pause_ns=4361460 bad=0
- `px1-btf-migration-20261010a/console.log.gz`: [    3.087880] probe (72) used greatest stack depth: 13688 bytes left

The extract contains 105 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px1-btf-migration-20261010a.tar.gz.001.csv](px1-btf-migration-20261010a.tar.gz.001.csv).
