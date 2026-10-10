# u-field-decls-cpp-20261005.tar.gz

Recorded 2026-10-10 from `results/u-field-decls-cpp-20261005.tar.gz`. Run date 2026-10-05 (name); lane U; stored allocation 28,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> `--field-load-dir` now emits the loader's three-column BTF ID, offset and size
> files directly from the C++ authority build, with a relative `programs.tsv`
> index. The directory must be empty so declarations from an earlier build
> cannot be reused by accident. On the pinned image, all 307 rows matched the
> review table exactly across 142 per-program files; a second write to the same
> directory was rejected without changing existing declarations. The physical
> field set is identical to the earlier 307-row output. M3's newer type-version
> hashes changed some review rows, while BTF IDs, offsets and sizes did not.
> Raw build output: `results/u-field-decls-cpp-20261005/`. The existing kernel
> load API accepts this numeric format; this build step did not load a new BPF
> program or change the last 891 compiled / 224 admitted result. Composed
> execution remains unmeasured in the unified pipeline.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-field-decls-cpp-20261005/field-load-2/14152.tsv`: rows=1
- `u-field-decls-cpp-20261005/field-load-2/13070.tsv`: rows=1
- `u-field-decls-cpp-20261005/field-load-2/12247.tsv`: rows=1
- `u-field-decls-cpp-20261005/fields-2.tsv`: rows=307
- `u-field-decls-cpp-20261005.tar.gz:artifact-counts`: regular_files=146
- `u-field-decls-cpp-20261005.tar.gz:artifact-counts`: member_bytes=123681

The extract contains 9,068 observation/field/table rows from 146 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 146 regular files and read 146 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-field-decls-cpp-20261005/field-load-2/14152.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-decls-cpp-20261005/field-load-2/13070.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-decls-cpp-20261005/field-load-2/12247.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-decls-cpp-20261005/field-load-2/12595.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-decls-cpp-20261005/field-load-2/3227.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-decls-cpp-20261005/field-load-2/13499.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-decls-cpp-20261005/field-load-2/13061.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-field-decls-cpp-20261005/field-load-2/3442.tsv: no unambiguous named header; cells retained by position, column meanings need review

142 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-field-decls-cpp-20261005.tar.gz.001.csv](u-field-decls-cpp-20261005.tar.gz.001.csv).
