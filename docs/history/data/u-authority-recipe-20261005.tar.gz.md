# u-authority-recipe-20261005.tar.gz

Recorded 2026-10-10 from `results/u-authority-recipe-20261005.tar.gz`. Run date 2026-10-05 (name); lane U; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The unified recipe can now build `cut_authority.cpp` and its BTF model from
> the same committed C++ revision as its LLVM passes. The opt-in
> `--build-cut-authority --program-type RAW_TRACEPOINT|SYSCALL` arguments put
> the tool path and hook type in the extraction configuration; optional
> `--field-ownership` adds the C++ field output. Python only copies complete
> C++ files and invokes the compiler. On the recorded full matching-image cut
> bindings, this prepared binary reported **1,507 distinct imports** and zero
> eligible registrations for the non-sleepable raw tracepoint hook. Its field
> declaration output contained **423 rows for 160 programs** and was byte
> identical to the earlier C++ result. Raw build and tables:
> `results/u-authority-recipe-20261005/`; build directory
> `.build/u-authority-recipe/`. This builds tables only; the latest complete
> unified compiler checkpoint is now **778/1,031** objects, with stock
> admission and composed execution still unmeasured.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-authority-recipe-20261005/field-load/14152.tsv`: rows=1
- `u-authority-recipe-20261005/field-load/13070.tsv`: rows=1
- `u-authority-recipe-20261005/field-load/12247.tsv`: rows=1
- `u-authority-recipe-20261005/import-report.tsv`: outcomes[1506].status=pointer_return_needs_lifetime
- `u-authority-recipe-20261005.tar.gz:artifact-counts`: regular_files=166
- `u-authority-recipe-20261005.tar.gz:artifact-counts`: member_bytes=156922

The extract contains 11,312 observation/field/table rows from 166 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 166 regular files and read 166 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-authority-recipe-20261005/field-load/14152.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authority-recipe-20261005/field-load/13070.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authority-recipe-20261005/field-load/12247.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authority-recipe-20261005/field-load/12595.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authority-recipe-20261005/field-load/13499.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authority-recipe-20261005/field-load/13218.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authority-recipe-20261005/field-load/13061.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-authority-recipe-20261005/field-load/3442.tsv: no unambiguous named header; cells retained by position, column meanings need review

160 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-authority-recipe-20261005.tar.gz.001.csv](u-authority-recipe-20261005.tar.gz.001.csv), [u-authority-recipe-20261005.tar.gz.002.csv](u-authority-recipe-20261005.tar.gz.002.csv).
