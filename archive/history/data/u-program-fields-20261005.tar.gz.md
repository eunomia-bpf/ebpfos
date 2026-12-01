# u-program-fields-20261005.tar.gz

Recorded 2026-10-10 from `results/u-program-fields-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 159,870,976 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The unchanged cut objects and registration image were rerun in nine
> four-vCPU KVM batches: **891 compiled / 224 admitted**, **165** native
> permission first failures, **0** exclusive-map failures, and **0**
> unregistered KOperation failures. Case 14092's console log spliced an RCU
> stall into both its `PROGRAM PASS` and case-return lines, initially making
> the parser count 223. Its intact `LOAD_RESULT 0` and a focused one-case
> guest retry both show admission; the parser now uses that load result when
> the human-readable lines are torn. The corrected rerun has exactly the same
> admitted IDs as the prior complete run. Raw evidence and hashes:
> `results/u-program-fields-20261005/`; prior run:
> `results/u-global-data-probe-20261004/full891/`.

Recorded command/input/tool observations:

- `u-program-fields-20261005/retry-14092/guest-0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 22:31:14 UTC 2026
- `u-program-fields-20261005/cut/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 22:31:14 UTC 2026
- `u-program-fields-20261005/cut/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 22:31:14 UTC 2026

Observed results (source statements, including failed attempts):

- `u-program-fields-20261005/retry-cut/coverage.tsv`: counts.first_failure.=1
- `u-program-fields-20261005/retry-cut/coverage.tsv`: outcomes[0].first_failure=
- `u-program-fields-20261005/retry-cut/coverage.tsv`: rows=1
- `u-program-fields-20261005/cut/guest-2/guest.log`: processed 67 insns (limit 1000000) max_states_per_insn 0 total_states 5 peak_states 5 mark_read 0
- `u-program-fields-20261005/cut/guest-2/guest.log`: libbpf: object '6455__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `u-program-fields-20261005/cut/guest-2/guest.log`: libbpf: failed to load object '/objects/6455__unit__closure.o'

The extract contains 15,855 observation/field/table rows from 17 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 973 regular files and read 67 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-program-fields-20261005.tar.gz.001.csv](u-program-fields-20261005.tar.gz.001.csv), [u-program-fields-20261005.tar.gz.002.csv](u-program-fields-20261005.tar.gz.002.csv).
