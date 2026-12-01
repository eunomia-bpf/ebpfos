# lk-cpp-cut-fallback-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-cut-fallback-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 897,024 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> M2 repinned during this run (`c3cbc63f`) to **1,015 / de109**. The same old-source
> artifacts load on image `d9246653...` with component flag 1024: **5 active
> programs / 5 unique source members**, 5 global/0 static, duplication 5/5=1.0,
> explicit joins 0; verifier time 1,789 us accepted / 2,365 us all attempts.
> This is compatibility only; new matching-image cut/manifest/compiler output
> and R composition are still needed. No old numeric IDs are reused for a new
> cohort build. No shared member or copy/L1 timing choice in this sample.
> Raw `results/lk-cpp-cut-fallback-20261005/`, per-call costs **unmeasured**,
> linked BusyBox composed **0**, new canonical running count **unmeasured**.
> General L1 cross-component call emission remains the compiler integration gap.
> No removed generator restored or called.

Recorded command/input/tool observations:

- `lk-cpp-cut-fallback-20261005/kvm-stock/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `lk-cpp-cut-fallback-20261005/kvm-stock/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `lk-cpp-cut-fallback-20261005/kvm-new-pin-final/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 08:08:16 UTC 2026

Observed results (source statements, including failed attempts):

- `lk-cpp-cut-fallback-20261005/kvm-stock/console.log`: tsc: Fast TSC calibration failed
- `lk-cpp-cut-fallback-20261005/kvm-stock/console.log`: libbpf: prog 'ebpfos_program_02af98d1e047': BPF program load failed: -EINVAL
- `lk-cpp-cut-fallback-20261005/plan-controls/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-cpp-cut-fallback-20261005/plan-controls/private-copy-plan.json`: summary.per_function_admitted=2
- `lk-cpp-cut-fallback-20261005/fault_in_kernel_space.log`: {"component": "cut:fault_in_kernel_space", "stage": "opened", "reason": "", "members": 1, "programs": 1, "admitted": null, "running": null, "per_call_cost": null, "composed_count": null, "global_members": 1, "static_members": 0, "planned_member_copies": 1, "planned_duplication": 1.0, "planned_scope_joins": 0, "pending_component_imports": [], "host_libbpf": "v1.3", "object": "/workspaces/repository/.build/lk-component-linker/cohort/cut:fault_in_kernel_space/linked.o"}
- `lk-cpp-cut-fallback-20261005/rcu_is_cpu_rrupt_from_idle.log`: {"component": "cut:rcu_is_cpu_rrupt_from_idle", "stage": "codegen", "reason": "<inline asm>:1:2: error: invalid register/token name", "members": 1, "programs": null, "admitted": null, "running": null, "per_call_cost": null, "composed_count": null, "global_members": 1, "static_members": 0, "planned_member_copies": 1, "planned_duplication": 1.0, "planned_scope_joins": 0, "pending_component_imports": []}
- `lk-cpp-cut-fallback-20261005/ksoftirqd_should_run-fixed.log`: {"component": "cut:ksoftirqd_should_run", "stage": "opened", "reason": "", "members": 1, "programs": 1, "admitted": null, "running": null, "per_call_cost": null, "composed_count": null, "global_members": 1, "static_members": 0, "planned_member_copies": 1, "planned_duplication": 1.0, "planned_scope_joins": 0, "pending_component_imports": [], "host_libbpf": "v1.3", "object": "/workspaces/repository/.build/lk-component-linker/cohort/cut:ksoftirqd_should_run/linked.o"}
- `lk-cpp-cut-fallback-20261005/irq_fpu_usable-fixed.log`: {"component": "cut:irq_fpu_usable", "stage": "opened", "reason": "", "members": 1, "programs": 1, "admitted": null, "running": null, "per_call_cost": null, "composed_count": null, "global_members": 1, "static_members": 0, "planned_member_copies": 1, "planned_duplication": 1.0, "planned_scope_joins": 0, "pending_component_imports": [], "host_libbpf": "v1.3", "object": "/workspaces/repository/.build/lk-component-linker/cohort/cut:irq_fpu_usable/linked.o"}

The extract contains 15,354 observation/field/table rows from 99 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 433 regular files and read 279 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-cut-fallback-20261005.tar.gz.001.csv](lk-cpp-cut-fallback-20261005.tar.gz.001.csv), [lk-cpp-cut-fallback-20261005.tar.gz.002.csv](lk-cpp-cut-fallback-20261005.tar.gz.002.csv).
