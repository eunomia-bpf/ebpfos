# lk-cpp-load-order-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-load-order-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 778,240 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Actual Clang/BTF host controls cover reversed input, closure, mismatches and
> cyclic `stubs_first` plans; existing planner/package/export controls pass.
> Four-vCPU old matching f696 KVM loads the five retained singleton units in
> C++ order: **5 active programs / 5 admitted functions**, **5 global / 0 static**,
> duplication **1.0**, explicit scope joins **0**, verifier **1,197 us** total.
> Raw `results/lk-cpp-load-order-20261005/`. **Per-call costs unmeasured / linked
> BusyBox composed 0**, admission/running gain zero. New 1,015/de109 matching
> running count remains unmeasured. The SCC plan is not cyclic runtime execution:
> stub binding, publication and source invocation were not attempted. General
> L1 cross-component emission and R composition remain open. No removed producer
> restored or called.

Recorded command/input/tool observations:

- `lk-cpp-load-order-20261005/export-controls/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-linked-btf-4oa9avop/image.c -o /tmp/lk-linked-btf-4oa9avop/image.o
- `lk-cpp-load-order-20261005/export-controls/commands.log`: COMMAND pahole -J /tmp/lk-linked-btf-4oa9avop/image.o
- `lk-cpp-load-order-20261005/export-controls/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-linked-btf-4oa9avop/image.o --out /tmp/lk-linked-btf-4oa9avop/types.json

Observed results (source statements, including failed attempts):

- `lk-cpp-load-order-20261005/export-controls/commands.log`: actual linked export BTF function type mismatch: foo
- `lk-cpp-load-order-20261005/export-controls/commands.log`: linked export refused: foo: loading image BTF function type mismatch or unavailable
- `lk-cpp-load-order-20261005/plan-controls/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-cpp-load-order-20261005/plan-controls/private-copy-plan.json`: summary.per_function_admitted=2
- `lk-cpp-load-order-20261005/components.tsv`: rows=5
- `lk-cpp-load-order-20261005/summary.json`: verification_total_us=1197
- `lk-cpp-load-order-20261005/summary.json`: composed_count=0
- `lk-cpp-load-order-20261005/summary.json`: new_1015_de109_running_count=null

The extract contains 5,924 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 20 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-load-order-20261005.tar.gz.001.csv](lk-cpp-load-order-20261005.tar.gz.001.csv).
