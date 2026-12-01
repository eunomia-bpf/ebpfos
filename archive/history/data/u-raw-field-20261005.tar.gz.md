# u-raw-field-20261005.tar.gz

Recorded 2026-10-10 from `results/u-raw-field-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 8,056,832 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/RAW-TRACEPOINT-FIELDS.md](../../archive/experiments/u-imports/RAW-TRACEPOINT-FIELDS.md):

> The focused load-only probe used the rebuilt U image in a four-vCPU KVM
> guest. It obtained a trusted `task_struct *` through the standard helper,
> read its scalar `flags` field, and wrote the same value back in BPF bytecode.
> Without a declaration the stock verifier rejected the program (`fd=-13`);
> with the exact guest BTF declaration (type 46244, offset 44, size 4) it
> admitted the program (`fd=3`). The program was never attached or executed,
> so this is an admission result, not evidence of object ownership or live
> composition. Guest reboot and QEMU exit were clean. Raw build and guest log:
> `results/u-raw-field-20261005/` and
> `results/u-audit-20261005/raw-field-kernel-build.log`.

Recorded command/input/tool observations:

- `u-raw-field-20261005/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 02:32:53 UTC 2026

Observed results (source statements, including failed attempts):

- `u-raw-field-20261005/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-raw-field-20261005/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-raw-field-20261005/qemu-exit-code.txt`: 0
- `u-raw-field-20261005/guest.log`: processed 4 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The extract contains 6 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 15 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-raw-field-20261005.tar.gz.001.csv](u-raw-field-20261005.tar.gz.001.csv).
