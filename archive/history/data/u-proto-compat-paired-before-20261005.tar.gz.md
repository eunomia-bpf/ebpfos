# u-proto-compat-paired-before-20261005.tar.gz

Recorded 2026-10-10 from `results/u-proto-compat-paired-before-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 131,072 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/PROTOTYPE-RECOVERY.md](../../archive/experiments/u-imports/PROTOTYPE-RECOVERY.md):

> Both builds used the existing ABI debug pass to name generated return storage
> arguments. The updated guest accepted object BTF and reached the stock
> verifier; no verifier limit changed. Raw guest logs, objects' build traces and
> load tables: `results/u-proto-compat-paired-before-20261005/` and
> `results/u-proto-compat-abi-debug-20261005/`. The import and source-record
> tests passed, including repeat-pass idempotence and unchanged executable
> sections. This one-root result is not a full canonical cohort rerun.

Recorded command/input/tool observations:

- `u-proto-compat-paired-before-20261005/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 08:08:16 UTC 2026
- `u-proto-compat-paired-before-20261005/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 08:08:16 UTC 2026

Observed results (source statements, including failed attempts):

- `u-proto-compat-paired-before-20261005/guest.log`: PROGRAM ebpfos_program FAIL fd=-2
- `u-proto-compat-paired-before-20261005/12374-5.log`: indirect_target	__split_vma	hw_failure_emergency_action_func	native_import
- `u-proto-compat-paired-before-20261005/guest-wire.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-proto-compat-paired-before-20261005/guest-wire.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-proto-compat-paired-before-20261005/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-proto-compat-paired-before-20261005/build.tsv`: outcomes[0].reason=
- `u-proto-compat-paired-before-20261005.tar.gz:artifact-counts`: regular_files=67
- `u-proto-compat-paired-before-20261005.tar.gz:artifact-counts`: member_bytes=1572503

The extract contains 10,133 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 67 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-proto-compat-paired-before-20261005.tar.gz.001.csv](u-proto-compat-paired-before-20261005.tar.gz.001.csv), [u-proto-compat-paired-before-20261005.tar.gz.002.csv](u-proto-compat-paired-before-20261005.tar.gz.002.csv).
