# p-section-order-20261005.tar.gz

Recorded 2026-10-10 from `results/p-section-order-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 188,416 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/SECTION-ORDER.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/SECTION-ORDER.md):

> Raw: `results/p-section-order-20261005/after/{summary,comparison}.json`,
> `build.tsv`, configs, extraction/LLVM failures and selected-root arms.
> One reused work variant is `.build/p-section-order/`; no image or IR resides
> under results. Native ABI and final residue bitcode stay in that build tree.

Recorded command/input/tool observations:

- `p-section-order-20261005/selected/before/1364-1.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/machine.so -passes=u-machine-imports,verify /workspaces/repository/.build/p-section-order/selected/functions/1364/0.bc -o /workspaces/repository/.build/p-section-order/selected/functions/1364/1.bc
- `p-section-order-20261005/differential-before.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/machine.so -passes=u-machine-imports,verify -S /tmp/section-machine-order-r6pq91zv/early.bc -o /tmp/section-machine-order-r6pq91zv/machine.ll
- `p-section-order-20261005/after/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/p-section-order/work/functions/3570/entry.bc -o /workspaces/repository/.build/p-section-order/work/functions/3570/entry-0.bc

Observed results (source statements, including failed attempts):

- `p-section-order-20261005/selected/before/result.json`: reason=LLVM ERROR: Broken module found, compilation aborted!
- `p-section-order-20261005/selected/before/1364-1.log`: LLVM ERROR: Broken module found, compilation aborted!
- `p-section-order-20261005/selected/before/1364-1.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/machine.so -passes=u-machine-imports,verify /workspaces/repository/.build/p-section-order/selected/functions/1364/0.bc -o /workspaces/repository/.build/p-section-order/selected/functions/1364/1.bc
- `p-section-order-20261005/residue/1345-remaining-asms.txt`: .error "extable_type_reg: bad register argument"
- `p-section-order-20261005/residue/1345-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `p-section-order-20261005/residue/1345-codegen.log`: error: couldn't allocate input reg for constraint '{ax}' at line 2158922357

The extract contains 2,937 observation/field/table rows from 207 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,505 regular files and read 866 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-section-order-20261005.tar.gz.001.csv](p-section-order-20261005.tar.gz.001.csv).
