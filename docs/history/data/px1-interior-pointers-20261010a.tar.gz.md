# px1-interior-pointers-20261010a.tar.gz

Recorded 2026-10-10 from `results/px1-interior-pointers-20261010a.tar.gz`. Run date 2026-10-10 (name); lane PX1; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/migration-interior-pointers/README.md](../../../experiments/proto/migration-interior-pointers/README.md):

> **What it teaches.** Field-value preservation is insufficient when object
> addresses change. Alias enumeration, pointer translation, pointee type and
> transactional publication are separate obligations. BTF supplies offsets;
> the prototype explicitly supplies the complete registry and alias list.
> Keeping a pointer to a widened field needs coordinated recompilation of its
> users, not just a new address. This does not solve pointer discovery,
> embedded objects, lock addresses or preservation of observable addresses.
> No concurrent migration or eBPF verification is claimed.
>
> **Raw.** `results/px1-interior-pointers-20261010a/`: compressed console/build
> logs, commands and summary.
>
> ```sh
> python3 experiments/proto/rcu-function-switch/run.py \
>   --probe experiments/proto/migration-interior-pointers --native --btf \
>   --out results/px1-interior-pointers-new
> ```

Recorded command/input/tool observations:

- `px1-interior-pointers-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-interior-pointers-20261010a/summary.txt`: PX1_RESULT objects=100000 scalar_migrate_ns=4055740 alias_remap_ns=1774590 stale_control=100000 bad=0 unsupported_rejected=2 failed_preflight=1 aliases_intact=1
- `px1-interior-pointers-20261010a/console.log.gz`: PX1_RESULT objects=100000 scalar_migrate_ns=4055740 alias_remap_ns=1774590 stale_control=100000 bad=0 unsupported_rejected=2 failed_preflight=1 aliases_intact=1
- `px1-interior-pointers-20261010a/summary.txt`: PX1_CONTROL retained_aliases=100000 stale_destination_objects=100000
- `px1-interior-pointers-20261010a/summary.txt`: PX1_REJECT reason=alias field removed
- `px1-interior-pointers-20261010a/summary.txt`: PX1_REJECT reason=alias pointee width changed
- `px1-interior-pointers-20261010a/console.log.gz`: [    2.871477] busybox (69) used greatest stack depth: 13840 bytes left
- `px1-interior-pointers-20261010a/console.log.gz`: [    2.922602] probe (72) used greatest stack depth: 13680 bytes left

The extract contains 86 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px1-interior-pointers-20261010a.tar.gz.001.csv](px1-interior-pointers-20261010a.tar.gz.001.csv).
