# p-machine-module-20261002.tar.gz

Recorded 2026-10-10 from `results/p-machine-module-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/module-machine/summary.md](../../../docs/history/retired-experiments/p-planner/module-machine/summary.md):

> U's root-directory + `lib/` + `kernel/locking/` cut retained 240 executable
> module-assembly sites in ten components. P decoded U's
> `results/u-imports-machine-ir-ref-37-20261002/module-assembly.tsv` with
> `tools/componentizer/plan/module_machine_frontier.py`. All 240 sites (48
> exact forms) are x86 `.static_call.text` trampolines: a relative `jmp` to a
> `__traceiter_*` function followed by the static-call UD signature. The
> defining `__SCT__tp_func_*` symbols have 73 direct references in remaining
> non-module IR, spanning 21 symbols. The other 167 sites have no detected
> direct reference; this does not prove they are unreachable. Raw classified
> sites and counts: `results/p-machine-module-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-machine-module-20261002/sites.tsv`: rows=241
- `p-machine-module-20261002/counts.tsv`: rows=7
- `p-machine-module-20261002.tar.gz:artifact-counts`: regular_files=2
- `p-machine-module-20261002.tar.gz:artifact-counts`: member_bytes=39230

The extract contains 1,977 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-machine-module-20261002/sites.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-machine-module-20261002/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-machine-module-20261002.tar.gz.001.csv](p-machine-module-20261002.tar.gz.001.csv), [p-machine-module-20261002.tar.gz.header-audit.csv](p-machine-module-20261002.tar.gz.header-audit.csv).
