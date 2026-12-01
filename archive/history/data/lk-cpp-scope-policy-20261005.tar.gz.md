# lk-cpp-scope-policy-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-scope-policy-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 32,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Host report/no-report BPF objects are byte-identical; actual typed-export/root
> controls preserve global boundaries, and existing scope/admission controls pass.
> Four-vCPU/3-GiB KVM, Linux 7.1.8 #50, LLVM 18.1.3, libbpf 1.8: one object loads
> two programs, admitting four synthetic members (2 global/2 static), two explicit
> scope pairs, duplication 4/4=1.0. Kernel BTF confirms the policy; verification
> wall time 3.357 ms (one observation). Global-opener controls reject unmatched
> preemption/RCU unlocks; an unmatched entry still rejects at return. Raw
> `results/lk-cpp-scope-policy-20261005/kvm-final/`; kvm/ retains an initial
> function-info-query harness failure after successful loads, fixed in final.

Recorded command/input/tool observations:

- `lk-cpp-scope-policy-20261005/kvm-final/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #50 SMP PREEMPT Mon Oct  5 06:59:57 UTC 2026
- `lk-cpp-scope-policy-20261005/kvm-final/host/commands.log`: COMMAND clang -target bpf -O2 -g -emit-llvm -c /workspaces/repository/experiments/lk-component-linker/scope-fixture.bpf.c -o /workspaces/repository/.build/lk-component-linker/scopes/input.bc
- `lk-cpp-scope-policy-20261005/kvm-final/host/commands.log`: COMMAND /workspaces/repository/.build/lk-component-linker/link --input /workspaces/repository/.build/lk-component-linker/scopes/input.bc --members /workspaces/repository/.build/lk-component-linker/scopes/members.txt --entry lk_scope_entry --entry lk_rcu_entry --out /workspaces/repository/.build/lk-component-linker/scopes/default.bc --graph /workspaces/repository/results/lk-cpp-scope-policy-20261005/kvm-final/host/default-calls.tsv --layout /workspaces/repository/results/lk-cpp-scope-policy-20261005/kvm-final/host/default-layout.tsv

Observed results (source statements, including failed attempts):

- `lk-cpp-scope-policy-20261005/kvm-final/console.log`: libbpf: prog 'lk_scope_entry': BPF program load failed: -EINVAL
- `lk-cpp-scope-policy-20261005/kvm-final/console.log`: libbpf: prog 'lk_scope_entry': failed to load: -EINVAL
- `lk-cpp-scope-policy-20261005/before/layout.tsv`: rows=6
- `lk-cpp-scope-policy-20261005/before/calls.tsv`: rows=8
- `lk-cpp-scope-policy-20261005/before/calls.tsv`: counts.kind.import_boundary=4
- `lk-cpp-scope-policy-20261005/admission/calls.tsv`: counts.kind.compiled_direct=7
- `lk-cpp-scope-policy-20261005/plan/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-cpp-scope-policy-20261005/plan/private-copy-plan.json`: summary.per_function_admitted=2

The extract contains 2,003 observation/field/table rows from 43 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 67 regular files and read 62 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-scope-policy-20261005.tar.gz.001.csv](lk-cpp-scope-policy-20261005.tar.gz.001.csv).
