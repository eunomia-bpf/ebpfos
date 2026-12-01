# p-loop-frontier-20261006.tar.gz

Recorded 2026-10-10 from `results/p-loop-frontier-20261006.tar.gz`. Run date 2026-10-06 (name); workstream P; stored allocation 577,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> These counts come from printed diagnostic lines, not a whole-tree opcode
> census; roots overlap and an earlier failure may hide later sites. Caller-held
> IRQ scopes need Q/L1's state contract; fault/alternative sections need U. No
> standalone CLI/STI is treated as a scalar operation or silently discarded.
>
> Raw host results, original ASan trace, selected source inventory, and copied
> R control diagnostics: **`results/p-loop-frontier-20261006.tar.gz`**.
> Large IR/images remain in canonical storage. P retains one active build tree.
>
> <a id="stack-calls"></a>

Recorded command/input/tool observations:

- `p-loop-frontier-20261006/14453-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-current-round/unified/functions/14453/12.bc -o /workspaces/repository/.build/r-current-round/unified/objects/14453.o
- `p-loop-frontier-20261006/3267-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-current-round/unified/functions/3267/12.bc -o /workspaces/repository/.build/r-current-round/unified/objects/3267.o
- `p-loop-frontier-20261006/13024-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-current-round/unified/functions/13024/12.bc -o /workspaces/repository/.build/r-current-round/unified/objects/13024.o

Observed results (source statements, including failed attempts):

- `p-loop-frontier-20261006/13366-codegen.log`: error: invalid operand in inline asm: 'shrl $$12,${0:k}
- `p-loop-frontier-20261006/13366-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `p-loop-frontier-20261006/3007-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `p-loop-frontier-20261006/13287-codegen.log`: LLVM ERROR: Named registers not implemented for this target
- `p-loop-frontier-20261006/13287-codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/r-current-round/unified/functions/13287/12.bc'.
- `p-loop-frontier-20261006/13287-codegen.log`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@__x64_sys_fcntl'

The extract contains 10,015 observation/field/table rows from 13 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 82 regular files and read 80 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-loop-frontier-20261006.tar.gz.001.csv](p-loop-frontier-20261006.tar.gz.001.csv), [p-loop-frontier-20261006.tar.gz.002.csv](p-loop-frontier-20261006.tar.gz.002.csv).
