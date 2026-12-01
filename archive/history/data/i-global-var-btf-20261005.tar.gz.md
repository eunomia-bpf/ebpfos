# i-global-var-btf-20261005.tar.gz

Recorded 2026-10-10 from `results/i-global-var-btf-20261005.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 10,534,912 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md](../../../docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md):

> Completed workstream evidence is now archived losslessly in
> `results/i-global-var-btf-20261005.tar.gz` (69 files, about 11 MiB).
> The `results/i-global-var-btf-20261005/...` paths below identify members of
> that archive; extracted copies and obsolete owned builds have been removed.
> R's stock and composed evidence is maintained separately by workstream R.

Recorded command/input/tool observations:

- `i-global-var-btf-20261005/compatibility-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 13:43:19 UTC 2026
- `i-global-var-btf-20261005/compatibility-load/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 13:43:19 UTC 2026
- `i-global-var-btf-20261005/upstream-kvm/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT Mon Oct  5 11:21:57 UTC 2026

Observed results (source statements, including failed attempts):

- `i-global-var-btf-20261005/checked-encode.log`: Ignoring variable '__TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT': DWARF has no matching ELF storage
- `i-global-var-btf-20261005/checked-encode.log`: Ignoring variable 'TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT': DWARF has no matching ELF storage
- `i-global-var-btf-20261005/prior-missing-vars.tsv`: rows=297
- `i-global-var-btf-20261005/host-audit.log`: libbpf: BTF loading error: -EPERM
- `i-global-var-btf-20261005/checked-host-audit.log`: libbpf: BTF loading error: -EPERM
- `i-global-var-btf-20261005/checked-kvm/console.log`: Unknown kernel command line parameters "nokaslr", will be passed to user space.
- `i-global-var-btf-20261005/checked-kvm/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `i-global-var-btf-20261005/checked-kvm/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The extract contains 47,502 observation/field/table rows from 32 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 69 regular files and read 65 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-global-var-btf-20261005.tar.gz.001.csv](i-global-var-btf-20261005.tar.gz.001.csv), [i-global-var-btf-20261005.tar.gz.002.csv](i-global-var-btf-20261005.tar.gz.002.csv), [i-global-var-btf-20261005.tar.gz.003.csv](i-global-var-btf-20261005.tar.gz.003.csv), [i-global-var-btf-20261005.tar.gz.004.csv](i-global-var-btf-20261005.tar.gz.004.csv), [i-global-var-btf-20261005.tar.gz.005.csv](i-global-var-btf-20261005.tar.gz.005.csv).
