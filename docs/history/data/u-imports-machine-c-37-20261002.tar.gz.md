# u-imports-machine-c-37-20261002.tar.gz

Recorded 2026-10-10 from `results/u-imports-machine-c-37-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 724,992 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-MACHINE-C-ROOTS.md](../../../experiments/u-imports/P-MACHINE-C-ROOTS.md):

> At the existing root-directory + `lib/` + `kernel/locking/` cut, the rule
> finds **240 C-root occurrences, 48 distinct names, across ten components**.
> These are executable-section references, not proof that a component route
> calls them; a later KOperation lowering may change the retained set.
> Original compiled imports stay **145/346** and unbound cross-subsystem C
> edges stay **769**. Object outcomes change from 26 unadmitted state, five
> codegen failures, six BPF ELFs to **27 state, five failures, five ELFs**.
> The lost ELF is inode: retaining four same-source `__traceiter_*` functions
> exposes eight writable static-call and tracepoint globals. Previously the
> emitted inode ELF failed libbpf on missing external BTF for
> `__traceiter_inode_set_ctime_to_ts`; the C definition had been dropped while
> its executable assembly reference remained. Raw 37-object coverage and
> per-component roots: `results/u-imports-machine-c-37-20261002/`.

Recorded command/input/tool observations:

- `u-imports-machine-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-machine-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/lowered.ll -o results/u-imports-machine-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/component.o
- `u-imports-machine-c-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-machine-c-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/lowered.ll -o results/u-imports-machine-c-37-20261002/components/fs/proc/base.c_proc_pid_set_comm_operations/component.o

Observed results (source statements, including failed attempts):

- `u-imports-machine-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: error: <unknown>:0:0: in function sscanf i32 (ptr, ptr, ...): variadic functions are not supported
- `u-imports-machine-c-37-20261002/components/fs/proc/base.c_proc_timens_offsets_operations/codegen.log`: LLVM ERROR: Cannot select: 0x61a5cb21ff90: ch = vaend 0x61a5cb1db7c0:1, FrameIndex:i64<0>, SrcValue:ch<0x61a5ca921840>, kernel/lib/vsprintf.c:3727:2
- `u-imports-machine-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/machine-c-roots.tsv`: rows=4
- `u-imports-machine-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/module-assembly.tsv`: rows=5
- `u-imports-machine-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv`: rows=0
- `u-imports-machine-c-37-20261002.tar.gz:artifact-counts`: member_bytes=4401849
- `u-imports-machine-c-37-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=5
- `u-imports-machine-c-37-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 46,497 observation/field/table rows from 327 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,113 regular files and read 1,108 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-machine-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-machine-c-37-20261002/components/fs/inode.c_inode_init_always_gfp.no_open_fops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-machine-c-37-20261002/components/fs/aio.c_aio_ring_fops/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-machine-c-37-20261002/components/fs/aio.c_aio_ring_fops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-machine-c-37-20261002/components/fs/aio.c_aio_ring_fops/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-machine-c-37-20261002/components/fs/binfmt_misc.c_bm_status_operations/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-machine-c-37-20261002/components/fs/binfmt_misc.c_bm_status_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-machine-c-37-20261002/components/fs/binfmt_misc.c_bm_status_operations/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review

104 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-machine-c-37-20261002.tar.gz.001.csv](u-imports-machine-c-37-20261002.tar.gz.001.csv), [u-imports-machine-c-37-20261002.tar.gz.002.csv](u-imports-machine-c-37-20261002.tar.gz.002.csv), [u-imports-machine-c-37-20261002.tar.gz.003.csv](u-imports-machine-c-37-20261002.tar.gz.003.csv), [u-imports-machine-c-37-20261002.tar.gz.004.csv](u-imports-machine-c-37-20261002.tar.gz.004.csv), [u-imports-machine-c-37-20261002.tar.gz.005.csv](u-imports-machine-c-37-20261002.tar.gz.005.csv), [u-imports-machine-c-37-20261002.tar.gz.006.csv](u-imports-machine-c-37-20261002.tar.gz.006.csv), [u-imports-machine-c-37-20261002.tar.gz.007.csv](u-imports-machine-c-37-20261002.tar.gz.007.csv), [u-imports-machine-c-37-20261002.tar.gz.008.csv](u-imports-machine-c-37-20261002.tar.gz.008.csv), [u-imports-machine-c-37-20261002.tar.gz.009.csv](u-imports-machine-c-37-20261002.tar.gz.009.csv).
