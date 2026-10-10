# u-imports-registration-37-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-registration-37-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 790,528 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-REGISTRATION-ASM.md](../../../experiments/u-imports/P-REGISTRATION-ASM.md):

> The root-directory + `lib/` + `kernel/locking/` cut still compiles in
> 141/346 original import occurrences. Its static frontier remains 799
> unbound cross-subsystem C edges (287 names), 179 generated-operation rows,
> 5,101 inline-assembly call sites, 398 linked C-state rows, and nine
> `jiffies` linker-symbol rows. Outcomes remain 26 unadmitted writable-state
> closures, five codegen failures, and six BPF ELFs. No compiled export or
> native donor was bound; static edges are not measured runtime `D_L`.
> Raw tables: `results/u-imports-registration-37-20261002/`.

Recorded command/input/tool observations:

- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-registration-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/lowered.ll -o results/u-imports-registration-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/component.o
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-registration-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/lowered.ll -o results/u-imports-registration-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/component.o

Observed results (source statements, including failed attempts):

- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: error: <unknown>:0:0: in function sscanf i32 (ptr, ptr, ...): variadic functions are not supported
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: LLVM ERROR: Cannot select: 0x636f6ce28fb0: ch = vaend 0x636f6cde47e0:1, FrameIndex:i64<0>, SrcValue:ch<0x636f6c52a840>, kernel/lib/vsprintf.c:3727:2
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: error: couldn't allocate output register for constraint '{cx}' at line 5342810
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: LLVM ERROR: Named registers not implemented for this target
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 1.	Running pass 'Function Pass Manager' on module 'results/u-imports-registration-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/lowered.ll'.
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@sscanf'
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_auxv_operations/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_auxv_operations/codegen.log`: <inline asm>:9:2: error: unknown directive
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_auxv_operations/codegen.log`: <inline asm>:10:2: error: unknown directive
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_single_file_operations/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_single_file_operations/codegen.log`: <inline asm>:9:2: error: unknown directive
- `u-imports-registration-37-20261002/components/fs/proc/base.c_proc_single_file_operations/codegen.log`: <inline asm>:10:2: error: unknown directive

The extract contains 41,757 observation/field/table rows from 254 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,017 regular files and read 1,010 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-registration-37-20261002/frontier-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-registration-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-registration-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/provider-slices.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-registration-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/donor-edges.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-registration-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/frontier.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-registration-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/koperations.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-registration-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-registration-37-20261002/components/fs/aio.c_aio_ring_fops/imports.tsv: no unambiguous named header; cells retained by position, column meanings need review

254 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-imports-registration-37-20261002.tar.gz.key-001.csv](u-imports-registration-37-20261002.tar.gz.key-001.csv), [u-imports-registration-37-20261002.tar.gz.key-002.csv](u-imports-registration-37-20261002.tar.gz.key-002.csv), [u-imports-registration-37-20261002.tar.gz.key-003.csv](u-imports-registration-37-20261002.tar.gz.key-003.csv), [u-imports-registration-37-20261002.tar.gz.key-004.csv](u-imports-registration-37-20261002.tar.gz.key-004.csv), [u-imports-registration-37-20261002.tar.gz.key-005.csv](u-imports-registration-37-20261002.tar.gz.key-005.csv), [u-imports-registration-37-20261002.tar.gz.key-006.csv](u-imports-registration-37-20261002.tar.gz.key-006.csv), [u-imports-registration-37-20261002.tar.gz.key-007.csv](u-imports-registration-37-20261002.tar.gz.key-007.csv), [u-imports-registration-37-20261002.tar.gz.key-008.csv](u-imports-registration-37-20261002.tar.gz.key-008.csv), [u-imports-registration-37-20261002.tar.gz.key-009.csv](u-imports-registration-37-20261002.tar.gz.key-009.csv).
