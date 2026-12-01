# p-loop-cleanup-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-cleanup-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 466,944 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/CLEANUP.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/CLEANUP.md):

> No first outcome changes. Raw evidence:
> `results/p-loop-cleanup-20261005/canonical/{build.tsv,summary.json,comparison.json}`;
> baseline `results/p-loop-exits-20261005/canonical/`. The matching full
> direct-entry guest is not configured; fixture admissions below add **zero
> BusyBox substitutions** and are not cohort admissions.

Recorded command/input/tool observations:

- `p-loop-cleanup-20261005/canonical/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/p-section-order/work/functions/3570/entry.bc -o /workspaces/repository/.build/p-section-order/work/functions/3570/entry-0.bc
- `p-loop-cleanup-20261005/canonical/11626-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/p-section-order/work/functions/11626/entry.bc -o /workspaces/repository/.build/p-section-order/work/functions/11626/entry-0.bc
- `p-loop-cleanup-20261005/canonical/14958-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/p-section-order/work/functions/14958/entry.bc -o /workspaces/repository/.build/p-section-order/work/functions/14958/entry-0.bc

Observed results (source statements, including failed attempts):

- `p-loop-cleanup-20261005/selected-before/5881-5.log`: indirect_target	rcu_core	hw_failure_emergency_action_func	native_import
- `p-loop-cleanup-20261005/selected-before/5881-5.log`: indirect_target	rcu_core	iget_failed	native_import
- `p-loop-cleanup-20261005/native.log`: LOOP_ITERATORS_NATIVE_PASS cases=1000 iterations=63 max_scopes=1
- `p-loop-cleanup-20261005/native.log`: LOOP_ITERATORS_NATIVE_PASS cases=1000 iterations=257 max_scopes=1
- `p-loop-cleanup-20261005/native.log`: LOOP_ITERATORS_NATIVE_PASS cases=1000 iterations=1024 max_scopes=1
- `p-loop-cleanup-20261005/native-first.log`: LOOP_ITERATORS_NATIVE_PASS cases=1000 iterations=257 scopes=2
- `p-loop-cleanup-20261005/native-first.log`: LOOP_ITERATORS_NATIVE_PASS cases=1000 iterations=1024 scopes=2
- `p-loop-cleanup-20261005/native-first.log`: LOOP_ITERATORS_NEGATIVE_PASS oversized_bound

The extract contains 3,108 observation/field/table rows from 210 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,555 regular files and read 885 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-loop-cleanup-20261005.tar.gz.001.csv](p-loop-cleanup-20261005.tar.gz.001.csv).
