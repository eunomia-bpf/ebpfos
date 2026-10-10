# u-imports-donor-c-20261002.tar.gz

Recorded 2026-10-10 from `results/u-imports-donor-c-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 64,778,240 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The strict zero-undefined closure hides C providers whose next calls are
> donor-dependent. With `--allow-donor-frontier`, the same generator includes
> only state-free, machine-free, direct-call C slices while preserving their
> unresolved symbols as counted donor edges. Two of the 16 three-dependency
> parents qualify: `blkdev_issue_flush` closes through `bio_init` and
> `submit_bio_wait` but exposes five donor calls; `find_task_by_pid_ns` closes
> through `idr_find`, whose `radix_tree_lookup` call compiles in under the
> existing `lib` boundary. Both bundles pass LLVM assembly and have no retained
> writable state, inline assembly, module assembly, or indirect call. Raw
> bundles and frontier: `results/u-imports-donor-c-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/machine-c-roots.tsv`: rows=2
- `u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/module-assembly.tsv`: rows=3
- `u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/imports.tsv`: rows=49
- `u-imports-donor-c-20261002.tar.gz:artifact-counts`: regular_files=585
- `u-imports-donor-c-20261002.tar.gz:artifact-counts`: member_bytes=416148005
- `u-imports-donor-c-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3

The extract contains 11,335 observation/field/table rows from 37 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 585 regular files and read 337 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/coverage.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/nsfs-trial/components/fs/nsfs.c_ns_file_operations/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/nsfs-trial/components/fs/nsfs.c_ns_file_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/nsfs-trial/components/fs/nsfs.c_ns_file_operations/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review

16 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-donor-c-20261002.tar.gz.001.csv](u-imports-donor-c-20261002.tar.gz.001.csv), [u-imports-donor-c-20261002.tar.gz.002.csv](u-imports-donor-c-20261002.tar.gz.002.csv).
