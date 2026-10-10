# u-imports-loader-c-debugfs-20261002.tar.gz

Recorded 2026-10-10 from `results/u-imports-loader-c-debugfs-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-MACHINE-C-ROOTS.md](../../../experiments/u-imports/P-MACHINE-C-ROOTS.md):

> Two focused C expansions show the next boundary. Adding same-build
> `fs/seq_file.c` resolves debugfs's `single_open` import but stops on
> `seq_file_cache` state (`results/u-imports-loader-c-debugfs-20261002/`).
> Adding `mm/mmap.c` resolves ramfs's `mm_get_unmapped_area` import. Without
> the new root rule, that trial emits an ELF whose first KVM loader failure
> moves to `__traceiter_vm_unmapped_area` (raw
> `results/u-imports-loader-c-ramfs-kvm-20261002/guest.log`). With the rule,
> two traceiter C functions stay in the closure and expose four writable
> static-call/tracepoint globals; codegen stops on unadmitted state (raw
> `results/u-imports-machine-c-ramfs-linked-20261002/`). These are counted
> state boundaries, not native donor bindings or measured runtime `D_L`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-imports-loader-c-debugfs-20261002/components/fs/debugfs/file.c_debugfs_devm_entry_ops/module-assembly.tsv`: rows=3
- `u-imports-loader-c-debugfs-20261002/components/fs/debugfs/file.c_debugfs_devm_entry_ops/imports.tsv`: rows=1
- `u-imports-loader-c-debugfs-20261002/components/fs/debugfs/file.c_debugfs_devm_entry_ops/imports.tsv`: counts.status.compiled=1
- `u-imports-loader-c-debugfs-20261002.tar.gz:artifact-counts`: regular_files=20
- `u-imports-loader-c-debugfs-20261002.tar.gz:artifact-counts`: member_bytes=175036
- `u-imports-loader-c-debugfs-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 245 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 20 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-loader-c-debugfs-20261002/components/fs/debugfs/file.c_debugfs_devm_entry_ops/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-loader-c-debugfs-20261002/components/fs/debugfs/file.c_debugfs_devm_entry_ops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-loader-c-debugfs-20261002/components/fs/debugfs/file.c_debugfs_devm_entry_ops/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-loader-c-debugfs-20261002/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-loader-c-debugfs-20261002/coverage.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-loader-c-debugfs-20261002.tar.gz.001.csv](u-imports-loader-c-debugfs-20261002.tar.gz.001.csv).
