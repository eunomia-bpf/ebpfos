# u-imports-subprogram-readwrite-20261001.tar.gz

Recorded 2026-10-10 from `results/u-imports-subprogram-readwrite-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 2,818,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> A focused unrestricted recursion for `generic_ro_fops` compiled both
> `kernel/locking/qspinlock.c` and `kernel/locking/mutex.c`, then stopped on
> five unadmitted writable globals; its 10 retained functions are global
> subprograms. Raw: `results/u-imports-cache-smoke-20261001/` and
> `results/u-imports-subprogram-readwrite-20261001/`. The unrestricted AIO
> expansion reached 118 further provider translation units in two rounds;
> the trial was interrupted before closure because its intermediate IR and
> provider set exhausted the shared build-space headroom. It is not included
> in the 37-object counts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-imports-subprogram-readwrite-20261001/components/fs/read_write.c_generic_ro_fops/imports.tsv`: rows=3
- `u-imports-subprogram-readwrite-20261001/components/fs/read_write.c_generic_ro_fops/imports.tsv`: counts.status.compiled=3
- `u-imports-subprogram-readwrite-20261001/components/fs/read_write.c_generic_ro_fops/frontier.tsv`: rows=10
- `u-imports-subprogram-readwrite-20261001.tar.gz:artifact-counts`: regular_files=21
- `u-imports-subprogram-readwrite-20261001.tar.gz:artifact-counts`: member_bytes=17922404
- `u-imports-subprogram-readwrite-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 365 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 21 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-subprogram-readwrite-20261001/components/fs/read_write.c_generic_ro_fops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-subprogram-readwrite-20261001/components/fs/read_write.c_generic_ro_fops/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-subprogram-readwrite-20261001/coverage.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-subprogram-readwrite-20261001.tar.gz.001.csv](u-imports-subprogram-readwrite-20261001.tar.gz.001.csv).
