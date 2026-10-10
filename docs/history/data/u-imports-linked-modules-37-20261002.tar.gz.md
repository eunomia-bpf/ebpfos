# u-imports-linked-modules-37-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-linked-modules-37-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 790,528 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-MODULE-COMPILE-IN.md](../../../experiments/u-imports/P-MODULE-COMPILE-IN.md):

> Raw closure tables and failures: `results/u-imports-linked-modules-37-20261002/`.
> A real four-vCPU KVM guest retried all six ELFs. Four stop at missing
> external BTF, one has an untyped `.text` entry, and one loads with no
> recognized program. **Zero programs reached the stock verifier; no
> execution or takeover occurred.** Raw guest log:
> `results/u-imports-linked-modules-kvm-20261002/guest.log`. The boot image
> is SHA-256 `0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`
> (Linux `7.1.8-00193-g72237ebe70b9-dirty`), newer than P's IR; layout
> parity was not re-established. Arena compat supplies isolation, not
> verification.

Recorded command/input/tool observations:

- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/lowered.ll -o results/u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/component.o
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/lowered.ll -o results/u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/component.o

Observed results (source statements, including failed attempts):

- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: error: <unknown>:0:0: in function sscanf i32 (ptr, ptr, ...): variadic functions are not supported
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: LLVM ERROR: Cannot select: 0x60f80ff4d2c0: ch = vaend 0x60f80ff08af0:1, FrameIndex:i64<0>, SrcValue:ch<0x60f80f63b170>, kernel/lib/vsprintf.c:3727:2
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: error: couldn't allocate output register for constraint '{cx}' at line 5342810
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: LLVM ERROR: Named registers not implemented for this target
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 1.	Running pass 'Function Pass Manager' on module 'results/u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/lowered.ll'.
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@sscanf'
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_auxv_operations/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_auxv_operations/codegen.log`: <inline asm>:9:2: error: unknown directive
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_auxv_operations/codegen.log`: <inline asm>:10:2: error: unknown directive
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_single_file_operations/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_single_file_operations/codegen.log`: <inline asm>:9:2: error: unknown directive
- `u-imports-linked-modules-37-20261002/components/fs/proc/base.c_proc_single_file_operations/codegen.log`: <inline asm>:10:2: error: unknown directive

The extract contains 41,757 observation/field/table rows from 254 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,017 regular files and read 1,010 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-linked-modules-37-20261002/frontier-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-linked-modules-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-linked-modules-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/provider-slices.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-linked-modules-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/donor-edges.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-linked-modules-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/frontier.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-linked-modules-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/koperations.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-linked-modules-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-linked-modules-37-20261002/components/fs/aio.c_aio_ring_fops/imports.tsv: no unambiguous named header; cells retained by position, column meanings need review

254 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-imports-linked-modules-37-20261002.tar.gz.key-001.csv](u-imports-linked-modules-37-20261002.tar.gz.key-001.csv), [u-imports-linked-modules-37-20261002.tar.gz.key-002.csv](u-imports-linked-modules-37-20261002.tar.gz.key-002.csv), [u-imports-linked-modules-37-20261002.tar.gz.key-003.csv](u-imports-linked-modules-37-20261002.tar.gz.key-003.csv), [u-imports-linked-modules-37-20261002.tar.gz.key-004.csv](u-imports-linked-modules-37-20261002.tar.gz.key-004.csv), [u-imports-linked-modules-37-20261002.tar.gz.key-005.csv](u-imports-linked-modules-37-20261002.tar.gz.key-005.csv), [u-imports-linked-modules-37-20261002.tar.gz.key-006.csv](u-imports-linked-modules-37-20261002.tar.gz.key-006.csv), [u-imports-linked-modules-37-20261002.tar.gz.key-007.csv](u-imports-linked-modules-37-20261002.tar.gz.key-007.csv), [u-imports-linked-modules-37-20261002.tar.gz.key-008.csv](u-imports-linked-modules-37-20261002.tar.gz.key-008.csv), [u-imports-linked-modules-37-20261002.tar.gz.key-009.csv](u-imports-linked-modules-37-20261002.tar.gz.key-009.csv).
