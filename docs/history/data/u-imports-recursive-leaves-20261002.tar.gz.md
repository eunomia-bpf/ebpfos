# u-imports-recursive-leaves-20261002.tar.gz

Recorded 2026-10-10 from `results/u-imports-recursive-leaves-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 52,350,976 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Of 287 prior C candidates, ten parent slices met the one-hop input shape;
> they referred to eight distinct providers. One complete closure passed:
> `__seq_puts` from `fs/seq_file.c` plus `strlen` from `lib/string.c`. The
> other provider slices still expose external references or writable state.
> Raw decisions and IR are in `results/u-imports-recursive-leaves-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-imports-recursive-leaves-20261002/closed-leaves.tsv`: rows=287
- `u-imports-recursive-leaves-20261002/closed-leaves.tsv`: counts.status.external_reference=260
- `u-imports-recursive-leaves-20261002/closed-leaves.tsv`: counts.status.indirect_call=6
- `u-imports-recursive-leaves-20261002.tar.gz:artifact-counts`: regular_files=518
- `u-imports-recursive-leaves-20261002.tar.gz:artifact-counts`: member_bytes=337962767
- `u-imports-recursive-leaves-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3

The extract contains 14,625 observation/field/table rows from 36 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 518 regular files and read 288 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-recursive-leaves-20261002/baseline-trial/components/fs/proc/root.c_proc_root_operations/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-recursive-leaves-20261002/baseline-trial/components/fs/proc/root.c_proc_root_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-recursive-leaves-20261002/baseline-trial/components/fs/proc/root.c_proc_root_operations/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-recursive-leaves-20261002/baseline-trial/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-recursive-leaves-20261002/baseline-trial/coverage.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-recursive-leaves-20261002/new-trial/components/fs/proc/root.c_proc_root_operations/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-recursive-leaves-20261002/new-trial/components/fs/proc/root.c_proc_root_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-recursive-leaves-20261002/new-trial/components/fs/proc/root.c_proc_root_operations/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review

15 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-recursive-leaves-20261002.tar.gz.001.csv](u-imports-recursive-leaves-20261002.tar.gz.001.csv), [u-imports-recursive-leaves-20261002.tar.gz.002.csv](u-imports-recursive-leaves-20261002.tar.gz.002.csv), [u-imports-recursive-leaves-20261002.tar.gz.003.csv](u-imports-recursive-leaves-20261002.tar.gz.003.csv).
