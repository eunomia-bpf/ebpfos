# lk-extern-imports-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-extern-imports-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/M3 compiled import handoff (2026-10-05):** `link.cpp` now uses extern
> FUNC BTF linkage for represented source imports. Defined global/static member
> copies are local subprograms, so a caller-only object no longer incorrectly
> requires another component exporting the same symbol. Absent refused manifest
> imports stay full-manifest diagnostics without blocking the compiled subset.
> Represented refused imports fail both collection and standalone object checks;
> the old standalone checker returned success for that actual invalid binding.
> Actual stale width/layout, missing dependencies, export and cyclic schedule
> controls pass. Native counted-U requirements and future emitted L1 binding
> records remain separate. No runtime installation or KVM execution claimed.
> Raw `results/lk-extern-imports-20261005.tar.gz`; completed own outputs removed.
> **New loads/admissions 0/0 / costs unmeasured / linked BusyBox composed 0**.
> R a306 remains 14/1,020 clean running; latest canonical 1,013-root / 983 has
> no matching-source composed measurement. General L1 import emission and linked
> publication remain open; no deleted generator restored/called.

Recorded command/input/tool observations:

- `lk-extern-imports-20261005/after/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-8le9kug5/image.c -o /tmp/lk-collection-8le9kug5/image.o
- `lk-extern-imports-20261005/after/commands.log`: COMMAND pahole -J /tmp/lk-collection-8le9kug5/image.o
- `lk-extern-imports-20261005/after/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-8le9kug5/image.o --out /tmp/lk-collection-8le9kug5/types.json

Observed results (source statements, including failed attempts):

- `lk-extern-imports-20261005/after/before-stale-single-plan.json`: refused_bindings[0].reason=loading image BTF function type mismatch or unavailable
- `lk-extern-imports-20261005/after/commands.log`: linked collection import refused: unused: loading image BTF function type mismatch or unavailable
- `lk-extern-imports-20261005/after/actual-cycle-plan.json`: summary.per_function_admitted=0
- `lk-extern-imports-20261005/after/before-stale-single-plan.json`: summary.per_function_admitted=0
- `lk-extern-imports-20261005/plans.log`: LK_CPP_PLAN_HOST_PASS typed bindings, refusals, SCC order, members, counted-native separation
- `lk-extern-imports-20261005/summary.json`: admitted_functions=0
- `lk-extern-imports-20261005/summary.json`: linked_busybox_composed_count=0

The extract contains 925 observation/field/table rows from 16 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 43 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-extern-imports-20261005.tar.gz.001.csv](lk-extern-imports-20261005.tar.gz.001.csv).
