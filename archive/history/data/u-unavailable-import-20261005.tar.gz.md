# u-unavailable-import-20261005.tar.gz

Recorded 2026-10-10 from `results/u-unavailable-import-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The cut now handles an import that has a native address but no source body
> and no permitted kfunc contract without aborting the entire split or leaving
> it as a native call. It records `unavailable_native_import` for that root,
> leaves its unit empty, and continues to emit other selected roots. Both
> orchestrators report that first failure distinctly. The LLVM fixture built
> a denied declaration and a healthy sibling in one pass; the denied root was
> empty, the sibling unit was emitted, and the binding table named the denied
> symbol. On the current 1,031-unit cut inventory, all 3,881 native-candidate
> edges have source bodies, so this branch affects zero current roots. Raw
> count: `results/u-unavailable-import-20261005/`. There was no new cohort
> codegen or guest load; the latest unified checkpoint is 369 built objects,
> with admitted and composed counts unmeasured.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-unavailable-import-20261005.tar.gz:artifact-counts`: regular_files=1
- `u-unavailable-import-20261005.tar.gz:artifact-counts`: member_bytes=133

The extract contains 3 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-unavailable-import-20261005.tar.gz.001.csv](u-unavailable-import-20261005.tar.gz.001.csv).
