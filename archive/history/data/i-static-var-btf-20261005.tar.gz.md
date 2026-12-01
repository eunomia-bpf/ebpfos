# i-static-var-btf-20261005.tar.gz

Recorded 2026-10-10 from `results/i-static-var-btf-20261005.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 98,304 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md](../../../docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md):

> The next encoder step includes function-local static storage under `global_var`:
> **9,446 VARs / zero overlaps / stock BTF_LOAD success in four-vCPU KVM** on
> 260's debug ELF. Its unique storage names supply 12 of the 53 previously missing
> first names in a306; 41 prior rows' names remain absent. This is metadata coverage
> across snapshots, not a new load or composed result. The default cached encoder
> is updated and the wrapper rebuilds it when the patch changes. M2/R: the next
> native-image build now includes these objects; capture fresh BTF and operation
> IDs, then rerun the unified producer before composition. Do not substitute the
> detached diagnostic BTF for the running image's BTF. Raw:
> `results/i-static-var-btf-20261005.tar.gz`. Main-metric movement for this step:
> **compiled +0 / admitted +0 / substituted +0 / clean running +0**.
> The new encoder's full-cohort admission and running result remains unmeasured;
> these zero deltas mean no new functions are counted from the metadata diagnostic.

Recorded command/input/tool observations:

- `i-static-var-btf-20261005/clang.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `i-static-var-btf-20261005/kvm/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #13 SMP PREEMPT Mon Oct  5 14:09:28 UTC 2026

Observed results (source statements, including failed attempts):

- `i-static-var-btf-20261005/encode.log`: Ignoring variable '__TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT': DWARF has no matching ELF storage
- `i-static-var-btf-20261005/encode.log`: Ignoring variable 'TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT': DWARF has no matching ELF storage
- `i-static-var-btf-20261005/static-vars.tsv`: rows=9446
- `i-static-var-btf-20261005/host-scan.log`: libbpf: BTF loading error: -EPERM
- `i-static-var-btf-20261005/kvm/console.log`: Unknown kernel command line parameters "nokaslr", will be passed to user space.
- `i-static-var-btf-20261005/kvm/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `i-static-var-btf-20261005/kvm/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The extract contains 55 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 21 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-static-var-btf-20261005.tar.gz.001.csv](i-static-var-btf-20261005.tar.gz.001.csv).
