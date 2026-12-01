# v-address-identity-one-20261004.tar.gz

Recorded 2026-10-10 from `results/v-address-identity-one-20261004.tar.gz`. Run date 2026-10-04 (name); workstream V; stored allocation 10,604,544 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The focused Linux 7.1.8 / Clang-LLVM 18.1.3 four-vCPU KVM run is
> `results/v-address-identity-one-20261004/`. It used the retained original
> image (SHA-256 `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`)
> and a previously extracted exact-image `set_task_cpu` unit, indexed as 0 in
> this one-unit input. It compiled **1/1** and admitted **0/1**. The first
> libbpf failure moved from `__fair_sched_class` to the mutable
> `__tracepoints` section, whose live contents cannot be copied into a BPF
> map. I discarded the candidate rule and restored the committed splitter.
> This was a focused diagnostic, not a 999-function canonical rerun. Measured
> gain: **0 verifier admissions and 0 composed BusyBox functions**.

Recorded command/input/tool observations:

- `v-address-identity-one-20261004/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `v-address-identity-one-20261004/guests/0/guest.log`: OPEN_FAIL -4005
- `v-address-identity-one-20261004/coverage.tsv`: counts.first_failure.libbpf_open_failed=1
- `v-address-identity-one-20261004/whole-forms.tsv`: rows=8
- `v-address-identity-one-20261004/whole-forms.tsv`: counts.kind.asm=8
- `v-address-identity-one-20261004/whole-forms.tsv`: counts.call_kind.call=8
- `v-address-identity-one-20261004/machine-table.tsv`: counts.call_kind.call=563
- `v-address-identity-one-20261004/machine-table.tsv`: counts.call_kind.callbr=11
- `v-address-identity-one-20261004/machine-table.tsv`: counts.call_kind.module=384

The extract contains 12,737 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 87 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [v-address-identity-one-20261004.tar.gz.001.csv](v-address-identity-one-20261004.tar.gz.001.csv), [v-address-identity-one-20261004.tar.gz.002.csv](v-address-identity-one-20261004.tar.gz.002.csv).
