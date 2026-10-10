# u-imports-state-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-state-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 909,312 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The 37-object bounded first pass at `results/u-imports-state-20261001/`
> still defines 324/346 starting import occurrences. Six more are removed by
> DCE; 16 stay external. Its reachable frontier has 5,034 unit-symbol rows:

Recorded command/input/tool observations:

- `u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/lowered.ll -o results/u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/component.o
- `u-imports-state-20261001/components/fs/read_write.c_generic_ro_fops/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-state-20261001/components/fs/read_write.c_generic_ro_fops/lowered.ll -o results/u-imports-state-20261001/components/fs/read_write.c_generic_ro_fops/component.o

Observed results (source statements, including failed attempts):

- `u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: <inline asm>:1:6: error: invalid register/token name
- `u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: <inline asm>:8:2: error: unknown directive
- `u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: <inline asm>:9:2: error: unknown directive
- `u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: error: couldn't allocate output register for constraint '{cx}' at line 5342810
- `u-imports-state-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv`: 0 data rows; columns: import, status
- `u-imports-state-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/frontier.tsv`: 0 data rows; columns: import
- `u-imports-state-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/koperations.tsv`: 0 data rows; columns: function, form_id, asm_b64, constraints_b64, call_b64
- `u-imports-state-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/state.tsv`: 0 data rows; columns: global, root
- `u-imports-state-20261001/components/fs/aio.c_aio_ring_fops/imports.tsv`: 7 data rows; columns: import, status
- `u-imports-state-20261001/components/fs/aio.c_aio_ring_fops/frontier.tsv`: 85 data rows; columns: import
- `u-imports-state-20261001/components/fs/debugfs/file.c_u32_array_fops/frontier.tsv`: 56 data rows; columns: import
- `u-imports-state-20261001/components/fs/debugfs/file.c_u32_array_fops/state.tsv`: 4 data rows; columns: global, root
- `u-imports-state-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/imports.tsv`: 14 data rows; columns: import, status
- `u-imports-state-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/frontier.tsv`: 97 data rows; columns: import
- `u-imports-state-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/state.tsv`: 4 data rows; columns: global, root
- `u-imports-state-20261001/coverage.tsv`: 37 data rows; columns: unit, status, resolved_original_imports, remaining_original_imports, inline_asm_calls, x86_intrinsics

The extract contains 6,044 observation/field/table rows from 120 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 363 regular files and read 357 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-state-20261001/frontier-bindings.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/aio.c_aio_ring_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/proc_net.c_proc_net_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_pid_attr_operations/frontier.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_pid_attr_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_pid_attr_operations/state.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/root.c_proc_root_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/inode.c_proc_iter_file_ops_compat/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/inode.c_proc_iter_file_ops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_sessionid_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/inode.c_proc_reg_file_ops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_pid_sched_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_auxv_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/inode.c_proc_reg_file_ops_compat/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_environ_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_loginuid_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_coredump_filter_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc/base.c_proc_single_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/nsfs.c_ns_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc_namespace.c_proc_mounts_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/proc_namespace.c_proc_mountstats_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/signalfd.c_signalfd_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/eventfd.c_eventfd_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/fat/file.c_fat_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/debugfs/file.c_u32_array_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-state-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [u-imports-state-20261001.tar.gz.key-001.csv](u-imports-state-20261001.tar.gz.key-001.csv), [u-imports-state-20261001.tar.gz.key-002.csv](u-imports-state-20261001.tar.gz.key-002.csv).
