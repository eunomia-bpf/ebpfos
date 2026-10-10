# p-machine-typed-20261002.tar.gz

Recorded 2026-10-10 from `results/p-machine-typed-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/module-machine/typed-summary.md](../../../docs/history/retired-experiments/p-planner/module-machine/typed-summary.md):

> All 240 retained executable assembly sites in U's ten component candidates
> are 48 distinct `__SCT__tp_func_*` trampolines. Each symbol has one consistent
> LLVM function declaration across P's in-Kbuild inventory. Each declaration
> matches the coarse ABI shape of its initial `__traceiter_*` target in the same
> build's `vmlinux` BTF: **48/48 symbols, covering 240/240 sites**. Of these,
> 73 sites across 21 symbols have direct references in the retained non-module
> IR. Per-symbol declarations, BTF IDs, and counts are in the untracked raw
> report at `results/p-machine-typed-20261002/typed-symbols.tsv`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-machine-typed-20261002/typed-counts.tsv`: rows=3
- `p-machine-typed-20261002/typed-symbols.tsv`: rows=48
- `p-machine-typed-20261002/typed-symbols.tsv`: counts.status.coarse_abi_match=48
- `p-machine-typed-20261002/counts.tsv`: rows=7
- `p-machine-typed-20261002.tar.gz:artifact-counts`: regular_files=4
- `p-machine-typed-20261002.tar.gz:artifact-counts`: member_bytes=46182

The extract contains 2,590 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-machine-typed-20261002/typed-counts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-machine-typed-20261002/sites.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-machine-typed-20261002/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-machine-typed-20261002.tar.gz.001.csv](p-machine-typed-20261002.tar.gz.001.csv), [p-machine-typed-20261002.tar.gz.header-audit.csv](p-machine-typed-20261002.tar.gz.header-audit.csv).
