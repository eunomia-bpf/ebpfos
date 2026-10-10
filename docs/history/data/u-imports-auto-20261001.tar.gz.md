# u-imports-auto-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-auto-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 946,176 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Of the 16 remaining original occurrences, 12 are generated operations or
> aggregate ABI imports, two are C state, and two call `snprintf`, whose build
> has ambiguous definitions. The first expansion exposes 10,294 reachable
> inline-asm call-site occurrences across 32 component copies. Two distinct
> assembly-provided symbols also appear at the frontier. A second expansion of
> ramfs compiled `arch_get_unmapped_area` and its top-down variant from
> `arch/x86/kernel/sys_x86_64.c`; it exposed eight more inline-asm sites and a
> six-argument local ABI failure. Thus 33/37 closures end at a KOperation or
> ABI codegen frontier. These call-site totals include repeated C copied into
> different components, not 10,302 distinct machine operations. The remaining
> inline asm has 294 distinct text/constraint forms (292 with nonempty asm),
> recorded in `P-KOPERATIONS.tsv` with site and component counts. Raw per-call
> IR and containing function are under `results/u-imports-auto-20261001/` for P.

From [experiments/u-imports/P-COMPILE-IN.md](../../../experiments/u-imports/P-COMPILE-IN.md):

> Of the 16 remaining original occurrences, 12 are generated operations or
> aggregate ABI imports, two are C state, and two call `snprintf`, whose build
> has ambiguous definitions. The first expansion exposes 10,294 reachable
> inline-asm call-site occurrences across 32 component copies. Two distinct
> assembly-provided symbols also appear at the frontier. A second expansion of
> ramfs compiled `arch_get_unmapped_area` and its top-down variant from
> `arch/x86/kernel/sys_x86_64.c`; it exposed eight more inline-asm sites and a
> six-argument local ABI failure. Thus 33/37 closures end at a KOperation or
> ABI codegen frontier. These call-site totals include repeated C copied into
> different components, not 10,302 distinct machine operations. The remaining
> inline asm has 294 distinct text/constraint forms (292 with nonempty asm),
> recorded in `P-KOPERATIONS.tsv` with site and component counts. Raw per-call
> IR and containing function are under `results/u-imports-auto-20261001/` for P.

Recorded command/input/tool observations:

- `u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/lowered.ll -o results/u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/component.o
- `u-imports-auto-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/binfmt_misc.c_bm_status_operations/lowered.ll -o results/u-imports-auto-20261001/components/fs/binfmt_misc.c_bm_status_operations/component.o
- `u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/lowered.ll -o results/u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/component.o
- `u-imports-auto-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/lowered.ll -o results/u-imports-auto-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/component.o
- `u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/lowered.ll -o results/u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/component.o
- `u-imports-auto-20261001/components/fs/proc/proc_net.c_proc_net_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/proc/proc_net.c_proc_net_operations/lowered.ll -o results/u-imports-auto-20261001/components/fs/proc/proc_net.c_proc_net_operations/component.o
- `u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_attr_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_attr_operations/lowered.ll -o results/u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_attr_operations/component.o
- `u-imports-auto-20261001/components/fs/proc/root.c_proc_root_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/proc/root.c_proc_root_operations/lowered.ll -o results/u-imports-auto-20261001/components/fs/proc/root.c_proc_root_operations/component.o

Observed results (source statements, including failed attempts):

- `u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/codegen.log`: error: couldn't allocate output register for constraint '{@ccs}' at line 2148659720
- `u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/codegen.log`: error: kernel/arch/x86/include/asm/bitops.h:75:3: in function filemap_fault i32 (ptr): unsupported atomic operation, please use 32/64 bit version
- `u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/codegen.log`: LLVM ERROR: Cannot select: 0x62d9f9d534f0: i32,ch = AtomicLoadAnd<(load store seq_cst (s8) on %ir.125)> 0x62d9f8ce9a30, 0x62d9f9bc7200, Constant:i32<127>, kernel/arch/x86/include/asm/bitops.h:75:3 @[ kernel/include/asm-generic/bitops/instrumented-atomic.h:42:2 @[ kernel/include/linux/page-flags.h:546:1 @[ kernel/mm/filemap.c:1208:3 @[ kernel/mm/filemap.c:1512:3 @[ kernel/mm/filemap.c:3619:3 ] ] ] ] ]
- `u-imports-auto-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: <inline asm>:1:6: error: invalid register/token name
- `u-imports-auto-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv`: 0 data rows; columns: import, status
- `u-imports-auto-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/frontier.tsv`: 0 data rows; columns: import
- `u-imports-auto-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/koperations.tsv`: 0 data rows; columns: function, form_id, asm_b64, constraints_b64, call_b64
- `u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/imports.tsv`: 7 data rows; columns: import, status
- `u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/frontier.tsv`: 85 data rows; columns: import
- `u-imports-auto-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/codegen.log`: <inline asm>:2:2: error: invalid register/token name
- `u-imports-auto-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/codegen.log`: <inline asm>:2:10: error: invalid register/token name
- `u-imports-auto-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/codegen.log`: LLVM ERROR: unimplemented opcode: 22
- `u-imports-auto-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/codegen.log`: 1.	Running pass 'Function Pass Manager' on module 'results/u-imports-auto-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/lowered.ll'.
- `u-imports-auto-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@__kmalloc_noprof'
- `u-imports-auto-20261001/coverage.tsv`: 37 data rows; columns: unit, status, resolved_original_imports, remaining_original_imports, inline_asm_calls, x86_intrinsics

The extract contains 5,643 observation/field/table rows from 85 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 379 regular files and read 374 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-auto-20261001/frontier-bindings.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/binfmt_misc.c_bm_status_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/proc_net.c_proc_net_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_attr_operations/frontier.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_attr_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/root.c_proc_root_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/inode.c_proc_iter_file_ops_compat/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/inode.c_proc_iter_file_ops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_sessionid_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/inode.c_proc_reg_file_ops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_sched_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_auxv_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/inode.c_proc_reg_file_ops_compat/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_environ_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_loginuid_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_coredump_filter_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc/base.c_proc_single_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/nsfs.c_ns_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc_namespace.c_proc_mounts_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/proc_namespace.c_proc_mountstats_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/signalfd.c_signalfd_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/eventfd.c_eventfd_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/fat/file.c_fat_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/debugfs/file.c_u32_array_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-auto-20261001/components/fs/efivarfs/file.c_efivarfs_file_operations/koperations.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [u-imports-auto-20261001.tar.gz.key-001.csv](u-imports-auto-20261001.tar.gz.key-001.csv).
