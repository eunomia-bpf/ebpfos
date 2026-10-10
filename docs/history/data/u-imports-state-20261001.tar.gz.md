# u-imports-state-20261001.tar.gz

Recorded 2026-10-10 from `results/u-imports-state-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 909,312 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> U now promotes surviving C definitions to global BPF subprograms after P's
> closure/DCE pass and removes inherited kernel text sections from those
> subprograms. Recursive discovery continues along C edges even when another
> path has inline assembly. Each intermediate IR is released before the next
> link. A retained native writable global stops object emission unless it has
> an admitted arena/map root; no such root was supplied for this P batch.
>
> The 37-object bounded first pass at `results/u-imports-state-20261001/`
> still defines 324/346 starting import occurrences. Six more are removed by
> DCE; 16 stay external. Its reachable frontier has 5,034 unit-symbol rows:
>
> | Frontier class | Rows | Distinct names |
> | --- | ---: | ---: |
> | Same-build C function, pending further compile-in | 4,008 | 1,173 |
> | C state, pending arena root | 909 | 137 |
> | Assembly-provided symbol | 14 | 2 |
> | Generated operation | 70 | 7 |
> | Linker-defined symbol without a leaf owner | 33 | 3 |

Recorded command/input/tool observations:

- `u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/lowered.ll -o results/u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/component.o
- `u-imports-state-20261001/components/fs/read_write.c_generic_ro_fops/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-imports-state-20261001/components/fs/read_write.c_generic_ro_fops/lowered.ll -o results/u-imports-state-20261001/components/fs/read_write.c_generic_ro_fops/component.o

Observed results (source statements, including failed attempts):

- `u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: <inline asm>:1:6: error: invalid register/token name
- `u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/codegen.log`: <inline asm>:8:2: error: unknown directive
- `u-imports-state-20261001/frontier-bindings.tsv`: rows=5035
- `u-imports-state-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/imports.tsv`: rows=0
- `u-imports-state-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/frontier.tsv`: rows=0
- `u-imports-state-20261001.tar.gz:artifact-counts`: member_bytes=6625843
- `u-imports-state-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=5
- `u-imports-state-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 78,327 observation/field/table rows from 151 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 363 regular files and read 358 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-state-20261001/frontier-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-state-20261001/components/fs/inode.c_inode_init_always_gfp.no_open_fops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-state-20261001/components/fs/aio.c_aio_ring_fops/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-state-20261001/components/fs/binfmt_misc.c_bm_status_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-state-20261001/components/fs/proc/base.c_proc_pid_set_timerslack_ns_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-state-20261001/components/fs/proc/base.c_proc_timens_offsets_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-state-20261001/components/fs/proc/base.c_proc_pid_set_comm_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-state-20261001/components/fs/proc/proc_net.c_proc_net_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review

39 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-state-20261001.tar.gz.001.csv](u-imports-state-20261001.tar.gz.001.csv), [u-imports-state-20261001.tar.gz.002.csv](u-imports-state-20261001.tar.gz.002.csv), [u-imports-state-20261001.tar.gz.003.csv](u-imports-state-20261001.tar.gz.003.csv), [u-imports-state-20261001.tar.gz.004.csv](u-imports-state-20261001.tar.gz.004.csv), [u-imports-state-20261001.tar.gz.005.csv](u-imports-state-20261001.tar.gz.005.csv), [u-imports-state-20261001.tar.gz.006.csv](u-imports-state-20261001.tar.gz.006.csv), [u-imports-state-20261001.tar.gz.007.csv](u-imports-state-20261001.tar.gz.007.csv), [u-imports-state-20261001.tar.gz.008.csv](u-imports-state-20261001.tar.gz.008.csv), [u-imports-state-20261001.tar.gz.009.csv](u-imports-state-20261001.tar.gz.009.csv), [u-imports-state-20261001.tar.gz.010.csv](u-imports-state-20261001.tar.gz.010.csv), [u-imports-state-20261001.tar.gz.011.csv](u-imports-state-20261001.tar.gz.011.csv), [u-imports-state-20261001.tar.gz.012.csv](u-imports-state-20261001.tar.gz.012.csv), [u-imports-state-20261001.tar.gz.013.csv](u-imports-state-20261001.tar.gz.013.csv), [u-imports-state-20261001.tar.gz.014.csv](u-imports-state-20261001.tar.gz.014.csv), [u-imports-state-20261001.tar.gz.015.csv](u-imports-state-20261001.tar.gz.015.csv).
