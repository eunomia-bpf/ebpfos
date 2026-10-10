# u-imports-linked-rootdir-37-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-linked-rootdir-37-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 790,528 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-LINKED-COMPILE-IN.md](../../../experiments/u-imports/P-LINKED-COMPILE-IN.md):

> Raw tables and failures: `results/u-imports-linked-rootdir-37-20261001/`.
> A real four-vCPU KVM guest retried the six ELFs: four stop at missing
> external BTF, one has an untyped `.text` entry, and one loads with no
> recognized program. **Zero programs reached the stock verifier; no
> execution or takeover occurred.** Raw guest log:
> `results/u-imports-linked-rootdir-kvm-20261001/guest.log`. The boot image
> is SHA-256 `0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`
> (Linux `7.1.8-00193-g72237ebe70b9-dirty`), newer than P's IR; layout
> parity was not re-established. Arena compat provides isolation, not
> verification.

Recorded command/input/tool observations:

- `u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/lowered.ll -o results/u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/component.o
- `u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/lowered.ll -o results/u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/component.o

Observed results (source statements, including failed attempts):

- `u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: error: <unknown>:0:0: in function sscanf i32 (ptr, ptr, ...): variadic functions are not supported
- `u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: LLVM ERROR: Cannot select: 0x5c4e090cbb40: ch = vaend 0x5c4e09087370:1, FrameIndex:i64<0>, SrcValue:ch<0x5c4e087b9170>, kernel/lib/vsprintf.c:3727:2
- `u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: error: couldn't allocate output register for constraint '{cx}' at line 5342810
- `u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: LLVM ERROR: Named registers not implemented for this target
- `u-imports-linked-rootdir-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv`: 0 data rows; columns: import, status
- `u-imports-linked-rootdir-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/provider-slices.tsv`: 0 data rows; columns: object, roots, ir
- `u-imports-linked-rootdir-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/donor-edges.tsv`: 0 data rows; columns: import, source, object, binding
- `u-imports-linked-rootdir-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/frontier.tsv`: 0 data rows; columns: import
- `u-imports-linked-rootdir-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/koperations.tsv`: 0 data rows; columns: function, form_id, asm_b64, constraints_b64, call_b64
- `u-imports-linked-rootdir-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/state.tsv`: 0 data rows; columns: global, root
- `u-imports-linked-rootdir-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/donor-edges.tsv`: 13 data rows; columns: import, source, object, binding
- `u-imports-linked-rootdir-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/frontier.tsv`: 33 data rows; columns: import
- `u-imports-linked-rootdir-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/state.tsv`: 2 data rows; columns: global, root
- `u-imports-linked-rootdir-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/recursion.tsv`: 3 data rows; columns: 1, /workspaces/repository/kernel/kernel/locking/osq_lock.c, osq_lock,osq_unlock
- `u-imports-linked-rootdir-37-20261001/coverage.tsv`: 37 data rows; columns: unit, status, resolved_original_imports, remaining_original_imports, inline_asm_calls, x86_intrinsics, unbound_donor_edges
- `u-imports-linked-rootdir-37-20261001/counts.tsv`: 4 data rows; columns: class, occurrences, distinct

The extract contains 3,809 observation/field/table rows from 222 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,011 regular files and read 1,004 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-linked-rootdir-37-20261001/frontier-bindings.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/aio.c_aio_ring_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/binfmt_misc.c_bm_status_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/proc_net.c_proc_net_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_pid_attr_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/root.c_proc_root_operations/donor-edges.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/root.c_proc_root_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/inode.c_proc_iter_file_ops_compat/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/inode.c_proc_iter_file_ops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_sessionid_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/inode.c_proc_reg_file_ops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/inode.c_proc_reg_file_ops_compat/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_environ_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_loginuid_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc/base.c_proc_coredump_filter_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/nsfs.c_ns_file_operations/provider-slices.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/nsfs.c_ns_file_operations/donor-edges.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/nsfs.c_ns_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc_namespace.c_proc_mounts_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/proc_namespace.c_proc_mountstats_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/autofs/root.c_autofs_root_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/autofs/root.c_autofs_dir_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/read_write.c_generic_ro_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/char_dev.c_def_chr_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/signalfd.c_signalfd_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/eventfd.c_eventfd_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/fat/file.c_fat_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/debugfs/file.c_u32_array_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-linked-rootdir-37-20261001/frontier-classes.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [u-imports-linked-rootdir-37-20261001.tar.gz.key-001.csv](u-imports-linked-rootdir-37-20261001.tar.gz.key-001.csv).
