# lk-retained-graph-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-retained-graph-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 57,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **U/I/R/M3 retained graph handoff (2026-10-05):** C++ cut derivation now
> follows calls through reachable `ebpfos.cut.retain` local bodies, including
> typed candidate metadata. A real two-level cut previously invented a native
> import of a BTF-less helper and omitted its actual callee's dependency. The
> correct group retains the private bodies; an existing M3 callee assignment
> stays intact and now supplies the real BTF binding/dependency-first order.
> Admitted roots/M3 functions remain boundaries even when retained provider
> copies exist, with authoritative units used for selected members. New
> `retained_local_functions` is diagnostic cache evidence, separate from census
> membership and exports; it grants no ownership/field authority. Source inputs
> unchanged; 12 host comparisons and direct/indirect/provider/import/SCC controls
> pass. The real two-entry compiler object opens: **4 source functions / 5 planned
> copies / duplication 1.25**, but its typed load refuses before verification
> because the retained kernel lacks native `bar` FUNC BTF. No attach/ELF repair.
> One-entry diagnostic stock-admits in four-vCPU #17 KVM: **1 load / 4 fixture
> functions / global 4, static 0 / duplication 1.0 / scope joins 0 / 102 us**.
> Earlier admission repeat contributes one further load (cumulative **2**).
> No invocation/publication. **Costs unmeasured / linked BusyBox composed 0 /
> BusyBox gain 0**. R's separate completed count stays **18/991**; c775 is ongoing.
> Raw `results/lk-retained-graph-20261005.tar.gz`; own completed outputs removed,
> no deleted producer used. General L1 import emission/full linked pu [context excerpt ends]

Recorded command/input/tool observations:

- `lk-retained-graph-20261005/collection-control/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-8hayi94w/image.c -o /tmp/lk-collection-8hayi94w/image.o
- `lk-retained-graph-20261005/collection-control/commands.log`: COMMAND pahole -J /tmp/lk-collection-8hayi94w/image.o
- `lk-retained-graph-20261005/collection-control/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-8hayi94w/image.o --out /tmp/lk-collection-8hayi94w/types.json

Observed results (source statements, including failed attempts):

- `lk-retained-graph-20261005/collection-control/commands.log`: actual linked import BTF function type mismatch: foo
- `lk-retained-graph-20261005/collection-control/commands.log`: actual linked import refused: foo: loading image BTF function type mismatch or unavailable
- `lk-retained-graph-20261005/assigned-plan.json`: components[0].per_function_admitted=1
- `lk-retained-graph-20261005/assigned-plan.json`: components[1].per_function_admitted=1
- `lk-retained-graph-20261005/assigned-plan.json`: summary.per_function_admitted=2
- `lk-retained-graph-20261005/provider-plan.json`: summary.per_function_admitted=2
- `lk-retained-graph-20261005/summary.json`: fixture_source_functions_admitted=4
- `lk-retained-graph-20261005/summary.json`: r_separate_completed_round.admitted=22

The extract contains 2,429 observation/field/table rows from 61 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 154 regular files and read 108 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-retained-graph-20261005.tar.gz.001.csv](lk-retained-graph-20261005.tar.gz.001.csv).
