# p-loop-iterators-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-iterators-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 204,800 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/ITERATORS.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/ITERATORS.md):

> Raw KVM: `results/p-loop-iterators-20261005/paired-index/` and
> `steps-regression/`. Native/regression logs:
> `results/p-unified-forms-20261005/iterators-native-final2.log` and
> `steps-native.log`. The initial out-of-line nullable-pointer rejection and
> the nonconverging counter attempt are retained under the same result root.
> The passing pair inlines both original and lifted source calls; it does not
> claim to solve native pointer admission.

Recorded command/input/tool observations:

- `p-loop-iterators-20261005/paired/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 03:18:44 UTC 2026
- `p-loop-iterators-20261005/paired/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `p-loop-iterators-20261005/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 03:18:44 UTC 2026

Observed results (source statements, including failed attempts):

- `p-loop-iterators-20261005/paired/console.log`: libbpf: prog 'step_entry': BPF program load failed: -ENOSPC
- `p-loop-iterators-20261005/paired/console.log`: libbpf: prog 'step_entry': failed to load: -ENOSPC
- `p-loop-iterators-20261005/paired/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-loop-iterators-20261005/paired/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-loop-iterators-20261005/steps-regression/console.log`: processed 723 insns (limit 1000000) max_states_per_insn 4 total_states 16 peak_states 16 mark_read 0
- `p-loop-iterators-20261005/steps-regression/console.log`: processed 744 insns (limit 1000000) max_states_per_insn 4 total_states 18 peak_states 17 mark_read 0
- `p-loop-iterators-20261005/steps-regression/console.log`: P_DIRECT_STEP_PASS calls=280 parent_entries=600 child_calls=600 child_entries=1200 cpus=4 starts=once completions=once leases=once stats=once

The extract contains 72 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 52 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-loop-iterators-20261005.tar.gz.001.csv](p-loop-iterators-20261005.tar.gz.001.csv).
