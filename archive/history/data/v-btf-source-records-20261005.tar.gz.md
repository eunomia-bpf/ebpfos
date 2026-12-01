# v-btf-source-records-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-source-records-20261005.tar.gz`. Run date 2026-10-05 (name); workstream V; stored allocation 77,266,944 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw inputs, compiler/source snapshots, regressions, comparisons, repeats,
> audits and guest output: `results/v-btf-source-records-20261005.tar.gz`.
> Per-root table. One build directory is
> reused; disposable build and guest filesystem outputs are removed.

Recorded command/input/tool observations:

- `v-btf-source-records-20261005/record-only/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-btf-source-records-20261005/record-only/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-btf-source-records-20261005/record-only/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `v-btf-source-records-20261005/14663-retarget.log`: opt: /workspaces/repository/results/v-btf-source-records-20261005/inputs/14663.bc: error: Could not open input file: No such file or directory
- `v-btf-source-records-20261005/record-only/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `v-btf-source-records-20261005/record-only/guests/0/qemu-exit-code.txt`: 0
- `v-btf-source-records-20261005/record-only-final-check.json`: counts.callx=0
- `v-btf-source-records-20261005/record-only-final-check.json`: counts.r11=0
- `v-btf-source-records-20261005/record-only-final-check.json`: counts.invalid_last=0

The extract contains 12,566 observation/field/table rows from 25 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 908 regular files and read 477 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-btf-source-records-20261005.tar.gz.001.csv](v-btf-source-records-20261005.tar.gz.001.csv), [v-btf-source-records-20261005.tar.gz.002.csv](v-btf-source-records-20261005.tar.gz.002.csv).
