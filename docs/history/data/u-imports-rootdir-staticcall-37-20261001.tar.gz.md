# u-imports-rootdir-staticcall-37-20261001.tar.gz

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
- `u-imports-rootdir-staticcall-37-20261001/frontier-bindings.tsv`: rows=1348
- `u-imports-rootdir-staticcall-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv`: rows=0
- `u-imports-rootdir-staticcall-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/provider-slices.tsv`: rows=0
- `u-imports-rootdir-staticcall-37-20261001.tar.gz:artifact-counts`: member_bytes=4491965
- `u-imports-rootdir-staticcall-37-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=7
- `u-imports-rootdir-staticcall-37-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 39,110 observation/field/table rows from 252 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 991 regular files and read 984 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-rootdir-staticcall-37-20261001/frontier-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-rootdir-staticcall-37-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-rootdir-staticcall-37-20261001/components/fs/aio.c_aio_ring_fops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-rootdir-staticcall-37-20261001/components/fs/aio.c_aio_ring_fops/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-rootdir-staticcall-37-20261001/components/fs/binfmt_misc.c_bm_status_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-rootdir-staticcall-37-20261001/components/fs/binfmt_misc.c_bm_status_operations/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-rootdir-staticcall-37-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review

66 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-rootdir-staticcall-37-20261001.tar.gz.001.csv](u-imports-rootdir-staticcall-37-20261001.tar.gz.001.csv), [u-imports-rootdir-staticcall-37-20261001.tar.gz.002.csv](u-imports-rootdir-staticcall-37-20261001.tar.gz.002.csv), [u-imports-rootdir-staticcall-37-20261001.tar.gz.003.csv](u-imports-rootdir-staticcall-37-20261001.tar.gz.003.csv), [u-imports-rootdir-staticcall-37-20261001.tar.gz.004.csv](u-imports-rootdir-staticcall-37-20261001.tar.gz.004.csv), [u-imports-rootdir-staticcall-37-20261001.tar.gz.005.csv](u-imports-rootdir-staticcall-37-20261001.tar.gz.005.csv), [u-imports-rootdir-staticcall-37-20261001.tar.gz.006.csv](u-imports-rootdir-staticcall-37-20261001.tar.gz.006.csv), [u-imports-rootdir-staticcall-37-20261001.tar.gz.007.csv](u-imports-rootdir-staticcall-37-20261001.tar.gz.007.csv), [u-imports-rootdir-staticcall-37-20261001.tar.gz.008.csv](u-imports-rootdir-staticcall-37-20261001.tar.gz.008.csv).
