# i-array-unified-sources-20261005.tar.gz

Recorded 2026-10-10 from `results/i-array-unified-sources-20261005.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 20,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/frozen-tool-shared-library-drift.md](../../../docs/lessons/frozen-tool-shared-library-drift.md):

> The 2026-10-05 I Step 40 record identifies R's `.build/r-dd9-route/compiler/pahole` resolving `libdwarves` from `.build/m2-canonical-de109/pahole-build/`, whose source predates incomplete-array completion. It directs subsequent links to the current encoder build and preservation of its shared-library dependencies. The same report retains the completed 1,062-root round at 791 compiled, 19 admitted/bound and 16 clean running; the variable fix cleared three paired resolution barriers but added no admitted or clean-running function. Raw compiler/image inputs and logs: `results/i-array-unified-20261005.tar.gz` and `results/i-array-unified-sources-20261005.tar.gz`. Native-global metadata documentation records pahole v1.31 plus the project metadata patch, rather than calling it unmodified upstream output.

Recorded command/input/tool observations:

- `i-array-unified-sources-20261005/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `i-array-unified-sources-20261005.tar.gz:artifact-counts`: regular_files=6
- `i-array-unified-sources-20261005.tar.gz:artifact-counts`: member_bytes=55627

The extract contains 11 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-array-unified-sources-20261005.tar.gz.001.csv](i-array-unified-sources-20261005.tar.gz.001.csv).
