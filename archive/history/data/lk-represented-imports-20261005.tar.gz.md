# lk-represented-imports-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-represented-imports-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/M3 compiled dependency handoff (2026-10-05):** collection scheduling
> now uses each ELF's checked `export_check.component_import_symbols`, not all
> imports in the full component manifest. The old planner falsely required an
> unused third component and classified a manifest-only reverse edge as a
> cycle. Both are corrected; an actual two-way ELF import still produces a
> `stubs_first` SCC, and a missing actual dependency still refuses. Top-level
> `dependency_order` retains the full manifest graph; use
> `linked_collection.dependency_order` for these compiled objects. Future L1
> thunks require emitted binding records. No runtime binding/stub installation
> or epoch execution is claimed. Raw
> `results/lk-represented-imports-20261005.tar.gz`. **New loads/admissions 0/0 /
> costs unmeasured / linked BusyBox composed 0**; R's recorded 11/993 and the
> current 1,004-root matching-source pipeline remain separate. Completed LK
> host outputs were removed before the build; deleted producers stay absent.

Recorded command/input/tool observations:

- `lk-represented-imports-20261005/collection/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-kgirvfrn/image.c -o /tmp/lk-collection-kgirvfrn/image.o
- `lk-represented-imports-20261005/collection/commands.log`: COMMAND pahole -J /tmp/lk-collection-kgirvfrn/image.o
- `lk-represented-imports-20261005/collection/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-kgirvfrn/image.o --out /tmp/lk-collection-kgirvfrn/types.json

Observed results (source statements, including failed attempts):

- `lk-represented-imports-20261005/build-first.log`: /workspaces/repository/tools/componentizer/component_link/link.cpp:1150:30: error: no viable overloaded '='
- `lk-represented-imports-20261005/collection/commands.log`: actual linked import BTF function type mismatch: foo
- `lk-represented-imports-20261005/build-first.log`: 1 error generated.
- `lk-represented-imports-20261005/collection/actual-cycle-plan.json`: summary.per_function_admitted=0
- `lk-represented-imports-20261005/summary.json`: observed_old_failure=unused manifest import required an unselected component
- `lk-represented-imports-20261005/summary.json`: admitted_functions=0
- `lk-represented-imports-20261005/summary.json`: linked_busybox_composed_count=0

The extract contains 560 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 26 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-represented-imports-20261005.tar.gz.001.csv](lk-represented-imports-20261005.tar.gz.001.csv).
