# p-callback-target-20261002.tar.gz

Recorded 2026-10-10 from `results/p-callback-target-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/import-layout/callback-targets.md](../../../docs/history/retired-archive/experiments/p-planner/import-layout/callback-targets.md):

> This is a bounded printed-layout comparison. Pointer targets nested inside
> `bio` or `sk_buff`, callback lifetime, calling context, and executable
> binding are unresolved. The planner cut and contract are unchanged. This
> was a static audit, with no guest execution.
>
> Raw reports, dumps, and the negative fixture are under
> `results/p-callback-target-20261002/`. Reproduce with:
>
> ```sh
> python3 tools/componentizer/plan/import_callback_target_compare.py \
>   --members results/p-typedef-member-20261002/typedef-member-checks.tsv \
>   --build results/p-planner-20261001/build \
>   --out results/p-callback-target-20261002
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-callback-target-20261002/fixture/targets/callback-target-checks.tsv`: counts.status.definition_mismatch=1
- `p-callback-target-20261002/fixture/layouts.tsv`: rows=1
- `p-callback-target-20261002/fixture/layouts.tsv`: counts.status.aggregate_layout_match=1
- `p-callback-target-20261002/fixture/targets/callback-target-checks.tsv`: rows=1
- `p-callback-target-20261002.tar.gz:artifact-counts`: regular_files=26
- `p-callback-target-20261002.tar.gz:artifact-counts`: member_bytes=100330
- `p-callback-target-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 26 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-callback-target-20261002.tar.gz.001.csv](p-callback-target-20261002.tar.gz.001.csv).
