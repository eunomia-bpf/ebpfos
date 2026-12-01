# px1-pipe-views-20261010b.tar.gz

Recorded 2026-10-10 from `results/px1-pipe-views-20261010b.tar.gz`. Run date 2026-10-10 (name); workstream PX1; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/px1-object-ops-reference.md](../../../docs/lessons/px1-object-ops-reference.md):

> The first run used `replace_fops` without `fops_get`: closing files depleted
> the module reference count, warned in `module_put`, and unloading produced an
> Oops (`results/px1-pipe-views-20261010b/`). Acquiring replacement references
> fixed removal. `no_llseek` is absent on this test kernel; creation uses
> `nonseekable_open`. End-state object bindings live in `docs/design.md`
> Per-process kernels; this is a native diagnostic, not a coexistence route.

Recorded command/input/tool observations:

- `px1-pipe-views-20261010b/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-pipe-views-20261010b/summary.txt`: PX1_PROCESS creator_view=2 iterations=10000 elapsed_ns=12454860 bad=0
- `px1-pipe-views-20261010b/summary.txt`: PX1_PROCESS creator_view=1 iterations=10000 elapsed_ns=23092580 bad=0
- `px1-pipe-views-20261010b/summary.txt`: PX1_CLIENT overlap_ns=12454860 inherited_object_view=1 task_view_after_change=2 bad=0
- `px1-pipe-views-20261010b/console.log.gz`: Segmentation fault
- `px1-pipe-views-20261010b.tar.gz:artifact-counts`: regular_files=4
- `px1-pipe-views-20261010b.tar.gz:artifact-counts`: member_bytes=12635

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-pipe-views-20261010b.tar.gz.001.csv](px1-pipe-views-20261010b.tar.gz.001.csv).
