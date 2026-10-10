# p-caller-residue-20261005.tar.gz

Recorded 2026-10-10 from `results/p-caller-residue-20261005.tar.gz`. Run date 2026-10-05 (name); lane P; stored allocation 11,546,624 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-source-caller/CONTEXT-ENTRY.md](../../../docs/history/toolchain-before-end-state/p-source-caller/CONTEXT-ENTRY.md):

> The native image SHA-256 is
> `182a3e9a3359f254540456d05a26ae58e734f57cd43dcca5b6182046cf1e08d5`.
> No kernel or verifier rule/budget change is needed. Large images/IR remain
> under their existing build/canonical paths.
>
> Raw evidence: `results/p-caller-residue-20261005.tar.gz` contains the native
> logs, LLVM inventory, affected-root compiler logs, merged table, byte
> comparisons, exact compiler configuration and stock/composed guests.
>
> ## Result

Recorded command/input/tool observations:

- `p-caller-residue-20261005/affected/11467-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-c775-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/p-x86-active/context/functions/11467/entry.bc -o /workspaces/repository/.build/p-x86-active/context/functions/11467/entry-0.bc
- `p-caller-residue-20261005/affected/11477-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-c775-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/p-x86-active/context/functions/11477/entry.bc -o /workspaces/repository/.build/p-x86-active/context/functions/11477/entry-0.bc
- `p-caller-residue-20261005/affected/11680-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-c775-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/p-x86-active/context/functions/11680/entry.bc -o /workspaces/repository/.build/p-x86-active/context/functions/11680/entry-0.bc

Observed results (source statements, including failed attempts):

- `p-caller-residue-20261005/affected/10788-codegen.log`: error: kernel-src/mm/util.c:140:3: in function uprobe_copy_process void (ptr, i64, ptr): A call to built-in function 'memcpy' is not supported.
- `p-caller-residue-20261005/affected/11411-codegen.log`: error: <unknown>:0:0: in function shmem_symlink void (ptr, ptr, ptr, ptr, ptr): unsupported dynamic stack allocation
- `p-caller-residue-20261005/affected/11411-codegen.log`: error: kernel-src/mm/shmem.c:4092:10: in function shmem_symlink void (ptr, ptr, ptr, ptr, ptr): 0x5a22e0d696e0: i64 = GlobalAddress<ptr @shmem_get_inode> 0, kernel-src/mm/shmem.c:4092:10 too many arguments
- `p-caller-residue-20261005/uprobe.tsv`: rows=8
- `p-caller-residue-20261005/uprobe.tsv`: counts.kind.asm=8
- `p-caller-residue-20261005/uprobe.tsv`: counts.call_kind.call=8

The extract contains 56,839 observation/field/table rows from 957 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,142 regular files and read 2,047 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-caller-residue-20261005/affected/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-caller-residue-20261005/affected/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-caller-residue-20261005/affected.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-caller-residue-20261005/partial-rebuild/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-caller-residue-20261005/partial-rebuild/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-caller-residue-20261005/target/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-caller-residue-20261005/target/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-caller-residue-20261005.tar.gz.001.csv](p-caller-residue-20261005.tar.gz.001.csv), [p-caller-residue-20261005.tar.gz.002.csv](p-caller-residue-20261005.tar.gz.002.csv), [p-caller-residue-20261005.tar.gz.003.csv](p-caller-residue-20261005.tar.gz.003.csv), [p-caller-residue-20261005.tar.gz.004.csv](p-caller-residue-20261005.tar.gz.004.csv), [p-caller-residue-20261005.tar.gz.005.csv](p-caller-residue-20261005.tar.gz.005.csv), [p-caller-residue-20261005.tar.gz.006.csv](p-caller-residue-20261005.tar.gz.006.csv), [p-caller-residue-20261005.tar.gz.007.csv](p-caller-residue-20261005.tar.gz.007.csv).
