# r-address-entry-20261005.tar.gz

Recorded 2026-10-10 from `results/r-address-entry-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 512,000 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-address-entry.md](../../../docs/history/runtime-before-end-state/composed-address-entry.md):

> M2/S can use `.build/r-f696-route/address-entry/objects-144/` for the next
> diagnostic, or `results/r-address-entry-20261005/selection/admitted-objects/`
> for the final package. Pass that directory and the reused route image to
> `experiments/m2-busybox-set/run-composed-kvm.sh`.

Recorded command/input/tool observations:

- `r-address-entry-20261005/all-available/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Sun Oct  4 22:34:48 UTC 2026
- `r-address-entry-20261005/control/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Sun Oct  4 22:34:48 UTC 2026
- `r-address-entry-20261005/final/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Sun Oct  4 22:34:48 UTC 2026

Observed results (source statements, including failed attempts):

- `r-address-entry-20261005/all-available/console.log`: libbpf: prog 'ebpfos_function_entry': BPF program load failed: -EACCES
- `r-address-entry-20261005/all-available/console.log`: libbpf: prog 'ebpfos_function_entry': failed to load: -EACCES
- `r-address-entry-20261005/test.log`: PASS: address analysis and 2084 native frame differentials; BPF emitted
- `r-address-entry-20261005/all-available/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-address-entry-20261005/all-available/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-address-entry-20261005/final/guest-result.txt`: done_second=7
- `r-address-entry-20261005/final/calls.tsv`: rows=28
- `r-address-entry-20261005/final/calls.tsv`: numeric.compiled_calls.count=28

The extract contains 969 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 18 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-address-entry-20261005.tar.gz.001.csv](r-address-entry-20261005.tar.gz.001.csv).
