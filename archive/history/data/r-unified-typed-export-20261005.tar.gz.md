# r-unified-typed-export-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-typed-export-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 11,149,312 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/UNIFIED.md](../../../docs/history/runtime-before-end-state/UNIFIED.md):

> Raw `results/r-unified-typed-export-20261005/`: complete compiler outcomes,
> comparison, compiler recipe/revision, program metadata, host-open table and
> diagnostics. Finished large logs are individually compressed as `.log.gz`.
> The 784 current objects remain in the reused `.build/r-f696-route/unified/`
> work directory; retired R build outputs were removed.

Recorded command/input/tool observations:

- `r-unified-typed-export-20261005/10724-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-f696-route/unified/functions/10724/7.bc -o /workspaces/repository/.build/r-f696-route/unified/objects/10724.o
- `r-unified-typed-export-20261005/12603-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-f696-route/unified/functions/12603/7.bc -o /workspaces/repository/.build/r-f696-route/unified/objects/12603.o
- `r-unified-typed-export-20261005/13283-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-f696-route/unified/functions/13283/7.bc -o /workspaces/repository/.build/r-f696-route/unified/objects/13283.o

Observed results (source statements, including failed attempts):

- `r-unified-typed-export-20261005/10724-codegen.log`: LLVM ERROR: unimplemented opcode: 22
- `r-unified-typed-export-20261005/12329-codegen.log`: error: <unknown>:0:0: in function ebpfos_function_entry ptr (ptr, ptr, ptr, i64, i64, ptr): stack arguments are not supported
- `r-unified-typed-export-20261005/10724-codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/r-f696-route/unified/functions/10724/7.bc'.
- `r-unified-typed-export-20261005/10724-codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@uprobe_copy_process'
- `r-unified-typed-export-20261005/11399-codegen.log`: error: kernel-src/mm/util.c:581:9: in function vm_mmap_pgoff void (ptr): 0x621fe5e46590: i64 = GlobalAddress<ptr @do_mmap> 0, kernel-src/mm/util.c:581:9 too many arguments
- `r-unified-typed-export-20261005/12573-entry.json`: __free_slab.error=native_btf_function_count_0
- `r-unified-typed-export-20261005/6749-codegen.log`: <inline asm>:1:2: error: invalid register/token name

The extract contains 60,237 observation/field/table rows from 1823 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 27,717 regular files and read 14,775 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-typed-export-20261005.tar.gz.001.csv](r-unified-typed-export-20261005.tar.gz.001.csv), [r-unified-typed-export-20261005.tar.gz.002.csv](r-unified-typed-export-20261005.tar.gz.002.csv), [r-unified-typed-export-20261005.tar.gz.003.csv](r-unified-typed-export-20261005.tar.gz.003.csv), [r-unified-typed-export-20261005.tar.gz.004.csv](r-unified-typed-export-20261005.tar.gz.004.csv), [r-unified-typed-export-20261005.tar.gz.005.csv](r-unified-typed-export-20261005.tar.gz.005.csv), [r-unified-typed-export-20261005.tar.gz.006.csv](r-unified-typed-export-20261005.tar.gz.006.csv), [r-unified-typed-export-20261005.tar.gz.007.csv](r-unified-typed-export-20261005.tar.gz.007.csv), [r-unified-typed-export-20261005.tar.gz.008.csv](r-unified-typed-export-20261005.tar.gz.008.csv), [r-unified-typed-export-20261005.tar.gz.009.csv](r-unified-typed-export-20261005.tar.gz.009.csv), [r-unified-typed-export-20261005.tar.gz.010.csv](r-unified-typed-export-20261005.tar.gz.010.csv).
