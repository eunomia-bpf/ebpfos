# v-btf-pointees-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-pointees-20261005.tar.gz`. Run date 2026-10-05 (name); workstream V; stored allocation 75,374,592 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw source/compiler snapshots, input bitcode, objects, compiler reports,
> repeat checks, form audit and wire/decoded guest logs:
> `results/v-btf-pointees-20261005.tar.gz`. One build directory was reused;
> disposable guest filesystems and completed bitcode outputs were removed.

Recorded command/input/tool observations:

- `v-btf-pointees-20261005/intermediate-guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-btf-pointees-20261005/intermediate-guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `v-btf-pointees-20261005/intermediate-guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `v-btf-pointees-20261005/14663-retarget.log`: opt: /workspaces/repository/results/v-btf-pointees-20261005/inputs/14663.bc: error: Could not open input file: No such file or directory
- `v-btf-pointees-20261005/repeat-summary-final.log`: Repeated modules 100 additional recovery 0 failed 0
- `v-btf-pointees-20261005/final-check.json`: counts.objects=100
- `v-btf-pointees-20261005/candidate/guests/2/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `v-btf-pointees-20261005/candidate/guests/2/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `v-btf-pointees-20261005/summary.json`: changed_verdict_or_class=0

The extract contains 12,775 observation/field/table rows from 22 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 898 regular files and read 470 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-btf-pointees-20261005.tar.gz.001.csv](v-btf-pointees-20261005.tar.gz.001.csv), [v-btf-pointees-20261005.tar.gz.002.csv](v-btf-pointees-20261005.tar.gz.002.csv).
