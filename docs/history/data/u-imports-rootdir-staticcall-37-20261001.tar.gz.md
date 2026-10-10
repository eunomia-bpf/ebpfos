# u-imports-rootdir-staticcall-37-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-rootdir-staticcall-37-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 856,064 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-SCOPED-COMPILE-IN.md](../../../experiments/u-imports/P-SCOPED-COMPILE-IN.md):

> Input is P's 37 x86-IR codegen objects from the exact Clang 18.1.3 Kbuild
> at `results/p-planner-20261001/build/`. This trial compiles reachable C
> from each root source directory, `lib/`, and `kernel/locking/`. Calls to C
> outside those source subtrees are recorded as **unbound** donor-dependent
> edges. The cut is by source directory, never by hand-selected import name.
> The `__SCT__` static-call trampoline family is classified as generated
> machine operations. Provider IR uses LLVM global DCE from each imported
> function root, retaining its reachable global definitions and internal
> helpers. Raw per-object tables and failures are under
> `results/u-imports-rootdir-staticcall-37-20261001/`.

Recorded command/input/tool observations:

- `u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/lowered.ll -o results/u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/component.o
- `u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/lowered.ll -o results/u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/component.o
- `u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_coredump_filter_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_coredump_filter_operations/lowered.ll -o results/u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_coredump_filter_operations/component.o

Observed results (source statements, including failed attempts):

- `u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: error: <unknown>:0:0: in function sscanf i32 (ptr, ptr, ...): variadic functions are not supported
- `u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: LLVM ERROR: Cannot select: 0x5ed18742c3b0: ch = vaend 0x5ed18742ece0:1, FrameIndex:i64<0>, SrcValue:ch<0x5ed186b2ef00>, kernel/lib/vsprintf.c:3727:2
- `u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: error: couldn't allocate output register for constraint '{cx}' at line 5342810
- `u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: LLVM ERROR: Named registers not implemented for this target
- `u-imports-rootdir-staticcall-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv`: 0 data rows; columns: import, status
- `u-imports-rootdir-staticcall-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/provider-slices.tsv`: 0 data rows; columns: object, roots, ir
- `u-imports-rootdir-staticcall-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/donor-edges.tsv`: 0 data rows; columns: import, source, object, binding
- `u-imports-rootdir-staticcall-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/frontier.tsv`: 0 data rows; columns: import
- `u-imports-rootdir-staticcall-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/koperations.tsv`: 0 data rows; columns: function, form_id, asm_b64, constraints_b64, call_b64
- `u-imports-rootdir-staticcall-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/state.tsv`: 0 data rows; columns: global, root
- `u-imports-rootdir-staticcall-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/provider-slices.tsv`: 11 data rows; columns: object, roots, ir
- `u-imports-rootdir-staticcall-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/donor-edges.tsv`: 17 data rows; columns: import, source, object, binding
- `u-imports-rootdir-staticcall-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/frontier.tsv`: 35 data rows; columns: import
- `u-imports-rootdir-staticcall-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/state.tsv`: 2 data rows; columns: global, root
- `u-imports-rootdir-staticcall-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/recursion.tsv`: 6 data rows; columns: 1, /workspaces/repository/kernel/kernel/locking/osq_lock.c, osq_lock,osq_unlock
- `u-imports-rootdir-staticcall-37-20261001/coverage.tsv`: 37 data rows; columns: unit, status, resolved_original_imports, remaining_original_imports, inline_asm_calls, x86_intrinsics, unbound_donor_edges

The extract contains 3,697 observation/field/table rows from 221 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 991 regular files and read 983 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-rootdir-staticcall-37-20261001/frontier-bindings.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/aio.c_aio_ring_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/binfmt_misc.c_bm_status_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/proc_net.c_proc_net_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_pid_attr_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/root.c_proc_root_operations/donor-edges.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/root.c_proc_root_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/inode.c_proc_iter_file_ops_compat/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/inode.c_proc_iter_file_ops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_sessionid_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/inode.c_proc_reg_file_ops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/inode.c_proc_reg_file_ops_compat/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_environ_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_loginuid_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_coredump_filter_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/nsfs.c_ns_file_operations/provider-slices.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/nsfs.c_ns_file_operations/donor-edges.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/nsfs.c_ns_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc_namespace.c_proc_mounts_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc_namespace.c_proc_mountstats_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/autofs/root.c_autofs_root_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/autofs/root.c_autofs_dir_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/read_write.c_generic_ro_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/char_dev.c_def_chr_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/signalfd.c_signalfd_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/eventfd.c_eventfd_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/fat/file.c_fat_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-rootdir-staticcall-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [u-imports-rootdir-staticcall-37-20261001.tar.gz.key-001.csv](u-imports-rootdir-staticcall-37-20261001.tar.gz.key-001.csv).
