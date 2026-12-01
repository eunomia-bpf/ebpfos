# px1-rollback-20261010a.tar.gz

Recorded 2026-10-10 from `results/px1-rollback-20261010a.tar.gz`. Run date 2026-10-10 (name); workstream PX1; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/migration-rollback/README.md](../../../experiments/proto/archive/runtime/migration-rollback/README.md):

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
> python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
>   --probe experiments/proto/archive/runtime/migration-rollback --native --btf \
>   --out results/px1-rollback-new
> ```

Recorded command/input/tool observations:

- `px1-rollback-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-rollback-20261010a/summary.txt`: PX1_ROLLBACK fail_at=0 staged=0 acquire_ns=59005240 pause_ns=1153250 changed_old_objects=0 old_binding=1
- `px1-rollback-20261010a/summary.txt`: PX1_ROLLBACK fail_at=1 staged=1 acquire_ns=7553700 pause_ns=805810 changed_old_objects=0 old_binding=1
- `px1-rollback-20261010a/summary.txt`: PX1_ROLLBACK fail_at=33333 staged=33333 acquire_ns=29852970 pause_ns=2061800 changed_old_objects=0 old_binding=1
- `px1-rollback-20261010a/console.log.gz`: PX1_RESULT failures=4 bad=0 old_calls_after=17689313 inplace_changed_objects=33333 shadow_bytes=3200000
- `px1-rollback-20261010a.tar.gz:artifact-counts`: regular_files=4
- `px1-rollback-20261010a.tar.gz:artifact-counts`: member_bytes=11055

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-rollback-20261010a.tar.gz.001.csv](px1-rollback-20261010a.tar.gz.001.csv).
