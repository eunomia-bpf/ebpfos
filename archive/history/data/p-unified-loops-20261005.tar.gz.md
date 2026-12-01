# p-unified-loops-20261005.tar.gz

Recorded 2026-10-10 from `results/p-unified-loops-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 22,253,568 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-unified-rounds.md](../../../docs/history/m2-busybox-unified-rounds.md):

> Lost compiler candidates: `folio_batch_move_lru` and `folios_put_refs`.
> Their loop lowering diagnostics report PHI nodes without an entry for each
> predecessor after the iterator rewrite. The raw failures remain in
> `results/p-unified-loops-20261005/11113-4.log` and `11107-4.log`.
> The third changed outcome is `vfs_parse_fs_param`: codegen stack limit to
> call argument limit, with no emitted object in either arm.

Recorded command/input/tool observations:

- `p-unified-loops-20261005/10724-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-unified-loops/functions/10724/6.bc -o /workspaces/repository/.build/p-unified-loops/objects/10724.o
- `p-unified-loops-20261005/11113-4.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-unified-loops/loops.so -passes=p-loop-iterators,p-loop-steps,verify /workspaces/repository/.build/p-unified-loops/functions/11113/3.bc -o /workspaces/repository/.build/p-unified-loops/functions/11113/4.bc
- `p-unified-loops-20261005/12603-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-unified-loops/functions/12603/6.bc -o /workspaces/repository/.build/p-unified-loops/objects/12603.o

Observed results (source statements, including failed attempts):

- `p-unified-loops-20261005/10724-codegen.log`: LLVM ERROR: unimplemented opcode: 22
- `p-unified-loops-20261005/12329-codegen.log`: error: <unknown>:0:0: in function ebpfos_function_entry ptr (ptr, ptr, ptr, i64, i64, ptr): stack arguments are not supported
- `p-unified-loops-20261005/10724-codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/p-unified-loops/functions/10724/6.bc'.
- `p-unified-loops-20261005/10724-codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@uprobe_copy_process'
- `p-unified-loops-20261005.tar.gz:artifact-counts`: regular_files=41795
- `p-unified-loops-20261005.tar.gz:artifact-counts`: member_bytes=29670583
- `p-unified-loops-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 41,795 regular files and read 21,941 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-unified-loops-20261005/returnaddr-residue.tsv: 10 rows disagree with the table header
- p-unified-loops-20261005/returnaddr-residue.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-unified-loops-20261005.tar.gz.001.csv](p-unified-loops-20261005.tar.gz.001.csv), [p-unified-loops-20261005.tar.gz.002.csv](p-unified-loops-20261005.tar.gz.002.csv), [p-unified-loops-20261005.tar.gz.003.csv](p-unified-loops-20261005.tar.gz.003.csv), [p-unified-loops-20261005.tar.gz.004.csv](p-unified-loops-20261005.tar.gz.004.csv), [p-unified-loops-20261005.tar.gz.005.csv](p-unified-loops-20261005.tar.gz.005.csv), [p-unified-loops-20261005.tar.gz.006.csv](p-unified-loops-20261005.tar.gz.006.csv), [p-unified-loops-20261005.tar.gz.007.csv](p-unified-loops-20261005.tar.gz.007.csv), [p-unified-loops-20261005.tar.gz.008.csv](p-unified-loops-20261005.tar.gz.008.csv), [p-unified-loops-20261005.tar.gz.009.csv](p-unified-loops-20261005.tar.gz.009.csv), [p-unified-loops-20261005.tar.gz.010.csv](p-unified-loops-20261005.tar.gz.010.csv), [p-unified-loops-20261005.tar.gz.011.csv](p-unified-loops-20261005.tar.gz.011.csv), [p-unified-loops-20261005.tar.gz.012.csv](p-unified-loops-20261005.tar.gz.012.csv), [p-unified-loops-20261005.tar.gz.013.csv](p-unified-loops-20261005.tar.gz.013.csv), [p-unified-loops-20261005.tar.gz.014.csv](p-unified-loops-20261005.tar.gz.014.csv), [p-unified-loops-20261005.tar.gz.015.csv](p-unified-loops-20261005.tar.gz.015.csv), [p-unified-loops-20261005.tar.gz.016.csv](p-unified-loops-20261005.tar.gz.016.csv), [p-unified-loops-20261005.tar.gz.017.csv](p-unified-loops-20261005.tar.gz.017.csv).
