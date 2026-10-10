# u-imports-guest-c-37-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-guest-c-37-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 589,824 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-GUEST-C-FEEDBACK.md](../../../experiments/u-imports/P-GUEST-C-FEEDBACK.md):

> The prior five-ELF four-vCPU KVM run reported two missing C imports.
> `single_open` maps to `fs/seq_file.c`; `mm_get_unmapped_area` maps to
> `mm/mmap.c`. The generated mapping is
> `results/u-imports-guest-c-37-20261002/guest-c-promotions.tsv`.

Recorded command/input/tool observations:

- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/lowered.ll -o results/u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/component.o
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/lowered.ll -o results/u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/component.o

Observed results (source statements, including failed attempts):

- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: error: <unknown>:0:0: in function sscanf i32 (ptr, ptr, ...): variadic functions are not supported
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: LLVM ERROR: Cannot select: 0x630b128f1e20: ch = vaend 0x630b128ad650:1, FrameIndex:i64<0>, SrcValue:ch<0x630b11ff4840>, kernel/lib/vsprintf.c:3727:2
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: error: couldn't allocate output register for constraint '{cx}' at line 5342810
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: LLVM ERROR: Named registers not implemented for this target
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 1.	Running pass 'Function Pass Manager' on module 'results/u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/lowered.ll'.
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@sscanf'
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_auxv_operations/codegen.log`: <inline asm>:9:2: error: unknown directive
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_auxv_operations/codegen.log`: <inline asm>:10:2: error: unknown directive
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_single_file_operations/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_single_file_operations/codegen.log`: <inline asm>:9:2: error: unknown directive
- `u-imports-guest-c-37-20261002/components/fs/proc/base.c_proc_single_file_operations/codegen.log`: <inline asm>:10:2: error: unknown directive
- `u-imports-guest-c-37-20261002/guest-c-promotions.tsv`: counts.status.same_build_c=2

The extract contains 46,797 observation/field/table rows from 328 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,110 regular files and read 1,106 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-guest-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/machine-c-roots.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-guest-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-guest-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-guest-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/provider-slices.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-guest-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/donor-edges.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-guest-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/frontier.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-guest-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/koperations.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-guest-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review

327 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-imports-guest-c-37-20261002.tar.gz.key-001.csv](u-imports-guest-c-37-20261002.tar.gz.key-001.csv), [u-imports-guest-c-37-20261002.tar.gz.key-002.csv](u-imports-guest-c-37-20261002.tar.gz.key-002.csv), [u-imports-guest-c-37-20261002.tar.gz.key-003.csv](u-imports-guest-c-37-20261002.tar.gz.key-003.csv), [u-imports-guest-c-37-20261002.tar.gz.key-004.csv](u-imports-guest-c-37-20261002.tar.gz.key-004.csv), [u-imports-guest-c-37-20261002.tar.gz.key-005.csv](u-imports-guest-c-37-20261002.tar.gz.key-005.csv), [u-imports-guest-c-37-20261002.tar.gz.key-006.csv](u-imports-guest-c-37-20261002.tar.gz.key-006.csv), [u-imports-guest-c-37-20261002.tar.gz.key-007.csv](u-imports-guest-c-37-20261002.tar.gz.key-007.csv), [u-imports-guest-c-37-20261002.tar.gz.key-008.csv](u-imports-guest-c-37-20261002.tar.gz.key-008.csv), [u-imports-guest-c-37-20261002.tar.gz.key-009.csv](u-imports-guest-c-37-20261002.tar.gz.key-009.csv).
