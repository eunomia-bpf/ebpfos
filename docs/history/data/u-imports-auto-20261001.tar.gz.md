# u-imports-auto-20261001.tar.gz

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

Recorded command/input/tool observations:

- `u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/lowered.ll -o results/u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/component.o
- `u-imports-auto-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/binfmt_misc.c_bm_status_operations/lowered.ll -o results/u-imports-auto-20261001/components/fs/binfmt_misc.c_bm_status_operations/component.o
- `u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/lowered.ll -o results/u-imports-auto-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/component.o

Observed results (source statements, including failed attempts):

- `u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/codegen.log`: error: couldn't allocate output register for constraint '{@ccs}' at line 2148659720
- `u-imports-auto-20261001/components/fs/aio.c_aio_ring_fops/codegen.log`: error: kernel/arch/x86/include/asm/bitops.h:75:3: in function filemap_fault i32 (ptr): unsupported atomic operation, please use 32/64 bit version
- `u-imports-auto-20261001/frontier-bindings.tsv`: rows=5047
- `u-imports-auto-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv`: rows=0
- `u-imports-auto-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/frontier.tsv`: rows=0
- `u-imports-auto-20261001.tar.gz:artifact-counts`: regular_files=379
- `u-imports-auto-20261001.tar.gz:artifact-counts`: member_bytes=7578154
- `u-imports-auto-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4

The extract contains 76,920 observation/field/table rows from 115 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 379 regular files and read 375 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-auto-20261001/frontier-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-auto-20261001/components/fs/ramfs/file-mmu.c_ramfs_file_operations/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-auto-20261001/coverage.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-auto-20261001.tar.gz.001.csv](u-imports-auto-20261001.tar.gz.001.csv), [u-imports-auto-20261001.tar.gz.002.csv](u-imports-auto-20261001.tar.gz.002.csv), [u-imports-auto-20261001.tar.gz.003.csv](u-imports-auto-20261001.tar.gz.003.csv), [u-imports-auto-20261001.tar.gz.004.csv](u-imports-auto-20261001.tar.gz.004.csv), [u-imports-auto-20261001.tar.gz.005.csv](u-imports-auto-20261001.tar.gz.005.csv), [u-imports-auto-20261001.tar.gz.006.csv](u-imports-auto-20261001.tar.gz.006.csv), [u-imports-auto-20261001.tar.gz.007.csv](u-imports-auto-20261001.tar.gz.007.csv), [u-imports-auto-20261001.tar.gz.008.csv](u-imports-auto-20261001.tar.gz.008.csv), [u-imports-auto-20261001.tar.gz.009.csv](u-imports-auto-20261001.tar.gz.009.csv), [u-imports-auto-20261001.tar.gz.010.csv](u-imports-auto-20261001.tar.gz.010.csv), [u-imports-auto-20261001.tar.gz.011.csv](u-imports-auto-20261001.tar.gz.011.csv), [u-imports-auto-20261001.tar.gz.012.csv](u-imports-auto-20261001.tar.gz.012.csv), [u-imports-auto-20261001.tar.gz.013.csv](u-imports-auto-20261001.tar.gz.013.csv), [u-imports-auto-20261001.tar.gz.014.csv](u-imports-auto-20261001.tar.gz.014.csv), [u-imports-auto-20261001.tar.gz.015.csv](u-imports-auto-20261001.tar.gz.015.csv).
