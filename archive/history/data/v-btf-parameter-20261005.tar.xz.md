# v-btf-parameter-20261005.tar.xz

Recorded 2026-10-10 from `results/v-btf-parameter-20261005.tar.xz`. Run date 2026-10-05 (name); workstream V; stored allocation 747,323,392 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: `results/v-btf-d93-context-20261005.tar.xz`, containing source units,
> compiler snapshots/plugins, object arms, source/hash and byte comparisons,
> all four guest wire logs and complete verdicts. Original source units reuse
> `results/v-btf-parameter-20261005.tar.xz`; the exact original prior objects
> reuse `results/v-btf-context-20261005.tar.xz`. Expanded evidence and owned
> build intermediates are deleted after archive integrity/artifact checks.
> The paired native-output control has zero bindings and demonstrates no
> composed execution. V composed gain is zero.

Recorded command/input/tool observations:

- `results/v-btf-parameter-20261005/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `results/v-btf-parameter-20261005/full-batches/0/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-parameter-20261005/full-batches/13/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `results/v-btf-parameter-20261005/full-batches/0/guests/0/guest.log`: PROGRAM ebpfos_program FAIL fd=-2
- `results/v-btf-parameter-20261005/full-batches/0/guests/0/guest.log`: libbpf: prog 'ebpfos_program': BPF program load failed: -EACCES
- `results/v-btf-parameter-20261005/full-cohort.tsv`: rows=1031
- `results/v-btf-parameter-20261005/full-batches/0/guests/0/guest.log`: LOAD_RESULT -22
- `results/v-btf-parameter-20261005/report-source/BTF-PARAMETER-GRAPHS.md`: loads in this run (73 focused plus 784 complete) have a single LOAD_RESULT,
- `results/v-btf-parameter-20261005/report-source/BTF-PARAMETER-GRAPHS.md`: Two focused guests initially survived shell-group termination because timeout
- `results/v-btf-parameter-20261005/report-source/BTF-PARAMETER-GRAPHS.md`: with that batch's exact initramfs argument after guest completion. No verdict

The extract contains 100,734 observation/field/table rows from 2223 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 36,360 regular files and read 18,331 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-btf-parameter-20261005.tar.xz.001.csv](v-btf-parameter-20261005.tar.xz.001.csv), [v-btf-parameter-20261005.tar.xz.002.csv](v-btf-parameter-20261005.tar.xz.002.csv), [v-btf-parameter-20261005.tar.xz.003.csv](v-btf-parameter-20261005.tar.xz.003.csv), [v-btf-parameter-20261005.tar.xz.004.csv](v-btf-parameter-20261005.tar.xz.004.csv), [v-btf-parameter-20261005.tar.xz.005.csv](v-btf-parameter-20261005.tar.xz.005.csv), [v-btf-parameter-20261005.tar.xz.006.csv](v-btf-parameter-20261005.tar.xz.006.csv), [v-btf-parameter-20261005.tar.xz.007.csv](v-btf-parameter-20261005.tar.xz.007.csv), [v-btf-parameter-20261005.tar.xz.008.csv](v-btf-parameter-20261005.tar.xz.008.csv), [v-btf-parameter-20261005.tar.xz.009.csv](v-btf-parameter-20261005.tar.xz.009.csv), [v-btf-parameter-20261005.tar.xz.010.csv](v-btf-parameter-20261005.tar.xz.010.csv), [v-btf-parameter-20261005.tar.xz.011.csv](v-btf-parameter-20261005.tar.xz.011.csv), [v-btf-parameter-20261005.tar.xz.012.csv](v-btf-parameter-20261005.tar.xz.012.csv), [v-btf-parameter-20261005.tar.xz.013.csv](v-btf-parameter-20261005.tar.xz.013.csv), [v-btf-parameter-20261005.tar.xz.014.csv](v-btf-parameter-20261005.tar.xz.014.csv).
