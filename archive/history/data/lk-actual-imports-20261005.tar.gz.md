# lk-actual-imports-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-actual-imports-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/M3 actual import-BTF handoff (2026-10-05):** `link.cpp` now checks a
> compiled caller's represented cross-component source imports against the
> resolved BTF prototype and interface layout versions. The previous plan
> accepted caller `foo(int)` with manifest/exporter `foo(long)` because its
> exported entry ABI was unchanged. That actual ELF is now refused, as is a
> 16->24-byte imported-pointee layout change behind a scalar entry. Matching
> contracts count **1 actual import in the caller / 0 in the exporter**; normal
> dependency/SCC and native-counting requirements are unchanged. Source imports
> absent from the compiled subset are not counted. Future lowered L1 thunks need
> their own emitted binding records; no runtime binding is established here.
> Raw `results/lk-actual-imports-20261005.tar.gz` retains the pre-fix acceptance
> and corrected binary controls. **New loads/admissions 0/0 / costs unmeasured /
> linked BusyBox composed 0**; no canonical running gain claimed.

Recorded command/input/tool observations:

- `lk-actual-imports-20261005/width-layout/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-2dvv6kru/image.c -o /tmp/lk-collection-2dvv6kru/image.o
- `lk-actual-imports-20261005/width-layout/commands.log`: COMMAND pahole -J /tmp/lk-collection-2dvv6kru/image.o
- `lk-actual-imports-20261005/width-layout/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-2dvv6kru/image.o --out /tmp/lk-collection-2dvv6kru/types.json

Observed results (source statements, including failed attempts):

- `lk-actual-imports-20261005/width-layout/commands.log`: actual linked import BTF function type mismatch: foo
- `lk-actual-imports-20261005/width-layout/commands.log`: linked collection import refused: foo: loading image BTF function type mismatch or unavailable
- `lk-actual-imports-20261005/width-layout/commands.log`: actual linked import interface type version mismatch: foo
- `lk-actual-imports-20261005/final/plan.json`: summary.per_function_admitted=0
- `lk-actual-imports-20261005/planner/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-actual-imports-20261005/planner/private-copy-plan.json`: summary.per_function_admitted=2

The extract contains 539 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 22 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-actual-imports-20261005.tar.gz.001.csv](lk-actual-imports-20261005.tar.gz.001.csv).
