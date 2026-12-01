# lk-private-storage-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-private-storage-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 516,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Four-vCPU #59 KVM executes the unchanged real pointer body with the namespaced
> map: **4 cumulative loads / 1 unique fixture admission / 4,000 native
> comparisons**, rebind/EIO first fault/rollback, zero active invocations.
> Source policy **0 global / 1 static**, duplication **1.0**, scope joins **0**,
> verification **1,590 us**. Raw `results/lk-private-storage-20261005/`; reusable
> host/control outputs `.build/lk-component-linker/private-storage/` and
> pointer provider/pairs `.build/lk-component-linker/pointer-storage/guest/`.
> `run-native-context-kvm.sh` supports `LK_ENTRY_VARIANT=pointer-storage` and
> `LK_ENTRY_COMPILER` for this recorded compiler snapshot. The synthetic fault
> provider matches exact image BTF typedefs; mismatches remain refused.

Recorded command/input/tool observations:

- `lk-private-storage-20261005/native-state-control/commands.log`: COMMAND clang -O1 -g -fPIC -emit-llvm -c /tmp/lk-unit-constants-hn82n411/source.c -o /tmp/lk-unit-constants-hn82n411/source.bc
- `lk-private-storage-20261005/native-state-control/commands.log`: COMMAND /workspaces/repository/.build/lk-component-linker/link --members /tmp/lk-unit-constants-hn82n411/members.txt --units /tmp/lk-unit-constants-hn82n411/units.tsv --out /tmp/lk-unit-constants-hn82n411/linked.bc --graph results/lk-private-storage-20261005/native-state-control/calls.tsv
- `lk-private-storage-20261005/native-state-control/commands.log`: LK_SCOPE_JOINS instances=0 analysis=explicit-kfunc-placement-only

Observed results (source statements, including failed attempts):

- `lk-private-storage-20261005/native-state-control/commands.log`: component unit data type mismatch: settings
- `lk-private-storage-20261005/native-state-control/layout-refusal.log`: component unit data type mismatch: settings
- `lk-private-storage-20261005/native-state-control/calls.tsv`: rows=0
- `lk-private-storage-20261005/initial-fault-fwd-refusal/fault-layout.tsv`: rows=3
- `lk-private-storage-20261005/planner/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-private-storage-20261005/planner/private-copy-plan.json`: summary.per_function_admitted=2

The extract contains 3,093 observation/field/table rows from 100 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 172 regular files and read 162 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-private-storage-20261005.tar.gz.001.csv](lk-private-storage-20261005.tar.gz.001.csv).
