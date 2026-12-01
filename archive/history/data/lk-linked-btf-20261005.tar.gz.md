# lk-linked-btf-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-linked-btf-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 4,595,712 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> The five admitted old-source diagnostic units pass. `vruntime_eligible` now
> refuses before load: emitted `cfs_rq` version `e072badd...` differs from
> manifest/image `13da8d83...`, despite the agreeing nominal function prototype.
> The actual driver reproduces this failure and removes its object; the prior
> stock `load_weight` argument rejection stays raw. V/M3: compare the emitted
> type graph/layout hashes in `results/lk-linked-btf-20261005/`; this check does
> not repair type recovery or grant field authority.

Recorded command/input/tool observations:

- `lk-linked-btf-20261005/host/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-linked-btf-lg33pymi/image.c -o /tmp/lk-linked-btf-lg33pymi/image.o
- `lk-linked-btf-20261005/host/commands.log`: COMMAND pahole -J /tmp/lk-linked-btf-lg33pymi/image.o
- `lk-linked-btf-20261005/host/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-linked-btf-lg33pymi/image.o --out /tmp/lk-linked-btf-lg33pymi/types.json

Observed results (source statements, including failed attempts):

- `lk-linked-btf-20261005/host/commands.log`: actual linked export BTF function type mismatch: foo
- `lk-linked-btf-20261005/host/commands.log`: linked export refused: foo: loading image BTF function type mismatch or unavailable
- `lk-linked-btf-20261005/plan-controls/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-linked-btf-20261005/plan-controls/private-copy-plan.json`: summary.per_function_admitted=2
- `lk-linked-btf-20261005/build-arch.log`: {"component": "cut:arch_cpu_idle_exit", "stage": "opened", "reason": "", "members": 1, "programs": 1, "admitted": null, "running": null, "per_call_cost": null, "composed_count": null, "global_members": 1, "static_members": 0, "planned_member_copies": 1, "planned_duplication": 1.0, "planned_scope_joins": 0, "pending_component_imports": [], "checked_typed_exports": 1, "host_libbpf": "v1.3", "object": "/workspaces/repository/.build/lk-component-linker/cohort/cut:arch_cpu_idle_exit/linked.o"}
- `lk-linked-btf-20261005/rcu_is_cpu_rrupt_from_idle-checked.json.gz`: summary.per_function_admitted=0
- `lk-linked-btf-20261005/summary.json`: admitted_functions=5
- `lk-linked-btf-20261005/summary.json`: composed_count=0

The extract contains 33,372 observation/field/table rows from 36 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 122 regular files and read 86 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-linked-btf-20261005.tar.gz.001.csv](lk-linked-btf-20261005.tar.gz.001.csv), [lk-linked-btf-20261005.tar.gz.002.csv](lk-linked-btf-20261005.tar.gz.002.csv), [lk-linked-btf-20261005.tar.gz.003.csv](lk-linked-btf-20261005.tar.gz.003.csv), [lk-linked-btf-20261005.tar.gz.004.csv](lk-linked-btf-20261005.tar.gz.004.csv), [lk-linked-btf-20261005.tar.gz.005.csv](lk-linked-btf-20261005.tar.gz.005.csv).
