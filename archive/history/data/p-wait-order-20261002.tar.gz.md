# p-wait-order-20261002.tar.gz

Recorded 2026-10-10 from `results/p-wait-order-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 647,168 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/effect-classification/wait-handoff.md](../../../docs/history/retired-archive/experiments/p-planner/effect-classification/wait-handoff.md):

> The follow-up planner pass retains each relevant E2 IR call record for this
> same-build provider. Its listing has `spin_unlock_irq` at
> `kernel/kernel/sched/wait.c:358`, `schedule` at `:359`, and `spin_lock_irq` at
> `:360`; all four local/combined contract occurrences now carry that listing.
> The pass iterates basic blocks while recording calls, so this listing and its
> debug locations do not establish path order, the same lock operand, or the
> held-lock precondition. Raw rerun: `results/p-wait-order-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-wait-order-20261002/raw/discovery.tsv`: rows=23084
- `p-wait-order-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-wait-order-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-wait-order-20261002/generated/boundary-summary.tsv`: rows=4
- `p-wait-order-20261002.tar.gz:artifact-counts`: regular_files=219
- `p-wait-order-20261002.tar.gz:artifact-counts`: member_bytes=7045359

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 219 regular files and read 219 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-wait-order-20261002.tar.gz.001.csv](p-wait-order-20261002.tar.gz.001.csv).
