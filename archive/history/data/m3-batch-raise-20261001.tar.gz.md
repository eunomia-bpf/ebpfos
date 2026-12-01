# m3-batch-raise-20261001.tar.gz

Recorded 2026-10-10 from `results/m3-batch-raise-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 75,296,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/STATUS.md):

> - Input: all 18 char/block/net rows in `archive/experiments/p-planner/coverage.tsv`, plus explicitly requested `drivers/block/null_blk`: 19 candidate rows, 12 distinct Linux C files. Planner SHA-256 is in raw `inputs.txt`.
> - Shared build: `.build/kernel-x86_64`; enabled `CONFIG_BLK_DEV_RAM=m` and `CONFIG_BLK_DEV_NULL_BLK=m` (which selects `CONFIG_CONFIGFS_FS=m`), then built `bzImage` and modules. Build evidence: `results/m3-batch-raise-20261001/build/`.
> - Compiler: Ubuntu clang 18.1.3. KVM guest: Linux 7.1.8-00157-g70335a992114-dirty, stock BPF verifier; the dirty suffix reflects concurrent kernel work.
> - Result: 9/19 candidate rows emit diagnostic BPF translation-unit objects; 6/19 source-derived method packages build, load, and take over live instances with fault fallback and return to native in KVM: `null_fops`, `zero_fops`, `full_fops`, `dummy`, `veth`, `null_blk`.
> - The `null_blk` method package passes although its whole `main.c` BPF object hits a backend error. The table separates `tu_compile` from `package_compile`; only package build + load + takeover count as complete.
> - Incremental cost: zero new effects, zero arch headers, zero per-driver implementation lines. Generic Kbuild metadata reuse and callback closure probing were added. Arena compat execution supplies isolation, not verification.
> - Ranked first failures (candidate rows): `bpf_codegen` 4; `unmapped_method_imports` 3 (`brd_fops` 14 unresolved closure symbols, `rng_chrdev_ops` 18, `mem_fops` 27); `c_frontend` 3 (`__put_user` for `port_fops`, `instruction_pointer` for both random classes); `arch_io` 1; `open_rebind [context excerpt ends]

Recorded command/input/tool observations:

- `m3-batch-raise-20261001/compile-trial3/inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-batch-raise-20261001/compile-trial2/inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-batch-raise-20261001/compile-trial4/inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `m3-batch-raise-20261001/compile-trial.log`: subprocess.CalledProcessError: Command '['nice', '-n', '10', 'make', '-C', '/workspaces/repository/kernel', 'O=/workspaces/repository/.build/kernel-x86_64', '-j4', 'bzImage', 'modules']' returned non-zero exit status 2.
- `m3-batch-raise-20261001/compile-trial5.tsv`: counts.first_failure.unmapped_method_imports=3
- `m3-batch-raise-20261001/final-batch.log`: compile drivers/block/brd.c: pass
- `m3-batch-raise-20261001/final-batch.log`: compile drivers/net/dummy.c: pass
- `m3-batch-raise-20261001.tar.gz:artifact-counts`: member_bytes=357850519
- `m3-batch-raise-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=40
- `m3-batch-raise-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=10

The extract contains 14,175 observation/field/table rows from 33 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,427 regular files and read 232 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-batch-raise-20261001.tar.gz.001.csv](m3-batch-raise-20261001.tar.gz.001.csv), [m3-batch-raise-20261001.tar.gz.002.csv](m3-batch-raise-20261001.tar.gz.002.csv), [m3-batch-raise-20261001.tar.gz.exceptions.csv](m3-batch-raise-20261001.tar.gz.exceptions.csv).
