# lk-scope-branches-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-scope-branches-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 32,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/P/U/M3 scope-placement handoff (2026-10-05):** the LLVM resolver now
> retains alternative scope sites across equal-depth branches. Previously a
> conditional opener stayed global, zero joins were reported, and its linked
> caller failed stock verification at the close. Four-vCPU KVM on retained #17
> now admits **2 programs / 4 fixture members**, **2 global / 2 static**, duplication
> **1.0**; old linked/Clang controls and the unmatched entry still reject. Stock
> verification **355 us**, load wall time **3.882 ms**. **4 site-pair candidates /
> 2 function pairs** are joined. Alternative-site combinations can overapproximate
> correlated paths; these are placement reports, not executed-pair counts or proofs.
> Unequal depths, loops, recursion and native-import effects remain unresolved;
> keep the stock verifier as oracle. Host typed boundaries remain global and
> cached input bodies are unchanged. No kernel or removed producer used.
> Raw `results/lk-scope-branches-20261005.tar.gz`; completed own outputs removed.
> **Costs unmeasured / linked BusyBox composed 0 / BusyBox admission gain 0**;
> R's separate a306 clean running count remains 14/1,020. General L1 import emission
> and matching-cohort linked publication/execution remain open.

Recorded command/input/tool observations:

- `lk-scope-branches-20261005/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `lk-scope-branches-20261005/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #17 SMP PREEMPT Mon Oct  5 13:34:26 UTC 2026
- `lk-scope-branches-20261005/effects/commands.log`: COMMAND clang -target bpf -O2 -g -emit-llvm -c /workspaces/repository/results/lk-scope-branches-20261005/effects/control.c -o /workspaces/repository/results/lk-scope-branches-20261005/effects/input.bc

Observed results (source statements, including failed attempts):

- `lk-scope-branches-20261005/console.log`: libbpf: prog 'lk_scope_entry': BPF program load failed: -EINVAL
- `lk-scope-branches-20261005/console.log`: libbpf: prog 'lk_scope_entry': failed to load: -EINVAL
- `lk-scope-branches-20261005/before-calls.tsv`: rows=10
- `lk-scope-branches-20261005/before-calls.tsv`: counts.kind.import_boundary=6
- `lk-scope-branches-20261005/before-calls.tsv`: counts.kind.compiled_direct=4
- `lk-scope-branches-20261005/typed-branches/unbalanced-calls.tsv`: counts.kind.compiled_direct=3
- `lk-scope-branches-20261005/typed-branches/unbalanced-layout.tsv`: rows=2
- `lk-scope-branches-20261005/typed-branches.log`: LK_SCOPE_POLICY_HOST_PASS report-independent ELF; 4 explicit joined pairs; two global/two static members; unmatched entry retained; cached input unchanged; KVM unmeasured

The extract contains 1,754 observation/field/table rows from 35 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 61 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-scope-branches-20261005.tar.gz.001.csv](lk-scope-branches-20261005.tar.gz.001.csv).
