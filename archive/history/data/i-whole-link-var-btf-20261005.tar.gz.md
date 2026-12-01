# i-whole-link-var-btf-20261005.tar.gz

Recorded 2026-10-10 from `results/i-whole-link-var-btf-20261005.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 192,512 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md](../../../docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md):

> Raw commands, inventories, source identities, tests and full stock KVM output
> are archived in `results/i-whole-link-var-btf-20261005.tar.gz`. The large native
> object/debug ELF, detached BTF and completed guest build are removed; only one
> small production plugin cache and the existing production encoder remain.

Recorded command/input/tool observations:

- `i-whole-link-var-btf-20261005/kvm/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Mon Oct  5 15:02:55 UTC 2026
- `i-whole-link-var-btf-20261005/kvm-final/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Mon Oct  5 15:02:55 UTC 2026

Observed results (source statements, including failed attempts):

- `i-whole-link-var-btf-20261005/native/pahole.log`: Ignoring variable '__TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT': DWARF has no matching ELF storage
- `i-whole-link-var-btf-20261005/native/pahole.log`: Ignoring variable 'TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT': DWARF has no matching ELF storage
- `i-whole-link-var-btf-20261005/kvm/console.log`: Unknown kernel command line parameters "nokaslr", will be passed to user space.
- `i-whole-link-var-btf-20261005/kvm/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `i-whole-link-var-btf-20261005/kvm/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `i-whole-link-var-btf-20261005/native/pahole.log`: Ignoring variable '__TRACE_SYSTEM____GFP_NOFAIL_BIT': DWARF has no matching ELF storage
- `i-whole-link-var-btf-20261005/native/pahole.log`: Ignoring variable 'TRACE_SYSTEM____GFP_NOFAIL_BIT': DWARF has no matching ELF storage
- `i-whole-link-var-btf-20261005/native/vars.tsv`: rows=9451

The extract contains 105 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-whole-link-var-btf-20261005.tar.gz.001.csv](i-whole-link-var-btf-20261005.tar.gz.001.csv).
