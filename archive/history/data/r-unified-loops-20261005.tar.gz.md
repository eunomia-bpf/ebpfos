# r-unified-loops-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-loops-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 9,506,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/UNIFIED.md](../../../docs/history/runtime-before-end-state/UNIFIED.md):

> The preceding native-entry loop attempt was stopped when this real entry form
> landed; `results/r-unified-loops-20261005/INCOMPLETE.md` marks its build prefix.
> Latest completed cohort result remains **778 built / 209 codegen / 42 entry /
> two lower**, with admission and execution unmeasured. The next executable round
> must use the generalized slot form; native call-site installation still requires the
> matching image compiled with I's native bridge and S's guest control path.

Recorded command/input/tool observations:

- `r-unified-loops-20261005/11113-4.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/unified-current/loops.so -passes=p-loop-iterators,p-loop-steps,verify /workspaces/repository/.build/r-f696-route/unified/functions/11113/3.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/11113/4.bc
- `r-unified-loops-20261005/12603-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-f696-route/unified/functions/12603/6.bc -o /workspaces/repository/.build/r-f696-route/unified/objects/12603.o
- `r-unified-loops-20261005/13283-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-f696-route/unified/functions/13283/6.bc -o /workspaces/repository/.build/r-f696-route/unified/objects/13283.o

Observed results (source statements, including failed attempts):

- `r-unified-loops-20261005/11113-4.log`: LLVM ERROR: Broken module found, compilation aborted!
- `r-unified-loops-20261005/12603-codegen.log`: error: kernel-src/mm/slub.c:4548:4: in function slab_alloc_node void (ptr, i32, i32, ptr): A call to built-in function 'memset' is not supported.
- `r-unified-loops-20261005/12570-entry.json`: free_to_partial_list.error=native_argument_count
- `r-unified-loops-20261005/3193-entry.json`: __dequeue_signal.error=native_parameter_type
- `r-unified-loops-20261005/18345-codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@add_interrupt_randomness'
- `r-unified-loops-20261005/12573-entry.json`: __free_slab.error=native_btf_function_count_0
- `r-unified-loops-20261005/6749-codegen.log`: <inline asm>:1:2: error: invalid register/token name

The extract contains 41,694 observation/field/table rows from 637 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12,735 regular files and read 6,691 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-loops-20261005.tar.gz.001.csv](r-unified-loops-20261005.tar.gz.001.csv), [r-unified-loops-20261005.tar.gz.002.csv](r-unified-loops-20261005.tar.gz.002.csv), [r-unified-loops-20261005.tar.gz.003.csv](r-unified-loops-20261005.tar.gz.003.csv), [r-unified-loops-20261005.tar.gz.004.csv](r-unified-loops-20261005.tar.gz.004.csv), [r-unified-loops-20261005.tar.gz.005.csv](r-unified-loops-20261005.tar.gz.005.csv), [r-unified-loops-20261005.tar.gz.006.csv](r-unified-loops-20261005.tar.gz.006.csv).
