# v-type-flow-20261005.tar.gz

Recorded 2026-10-10 from `results/v-type-flow-20261005.tar.gz`. Run date 2026-10-05 (name); workstream V; stored allocation 94,044,160 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> A shared loader change caused six pre-boot link failures against frozen
> libbpf. Their failures are retained; snapshotting the original harness and
> loader source let all six batches complete. Every completed guest prints
> `F_GUEST_END` before the existing exit-helper `ioperm` failure and init panic.
> Raw evidence: `results/v-type-flow-20261005.tar.gz`. Completed build outputs
> were compressed and disposable guest filesystem copies removed. The 30
> previous focused form retries remain repaired; 88 first-form failures still
> exist in the frozen selection. **End counts: 892 compiled / 222 admitted;
> (a)/(b)/(c) 101/57/512. V type and composed gains: 0.**

Recorded command/input/tool observations:

- `v-type-flow-20261005/typed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-type-flow-20261005/full-load/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-type-flow-20261005/full-load/guests/4/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `v-type-flow-20261005/trial.log`: PAIR 96 proc_self_get_link fail fail 0
- `v-type-flow-20261005/discovery.log`: indirect_candidates	__traceiter_x86_fpu_xstate_check_failed	263	533	type
- `v-type-flow-20261005/trial-summary.json`: counts.control.classes.c=42
- `v-type-flow-20261005/trial-summary.json`: counts.control.classes.b=37
- `v-type-flow-20261005/trial-summary.json`: counts.control.classes.a=21
- `v-type-flow-20261005/cache/native-btf-functions.txt`: trace_raw_output_percpu_alloc_percpu_fail
- `v-type-flow-20261005/cache/native-btf-functions.txt`: tracefs_failed_creating
- `v-type-flow-20261005/cache/native-btf-functions.txt`: tty_ldisc_failto

The extract contains 30,423 observation/field/table rows from 25 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 158 regular files and read 96 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-type-flow-20261005.tar.gz.001.csv](v-type-flow-20261005.tar.gz.001.csv), [v-type-flow-20261005.tar.gz.002.csv](v-type-flow-20261005.tar.gz.002.csv), [v-type-flow-20261005.tar.gz.003.csv](v-type-flow-20261005.tar.gz.003.csv), [v-type-flow-20261005.tar.gz.004.csv](v-type-flow-20261005.tar.gz.004.csv).
