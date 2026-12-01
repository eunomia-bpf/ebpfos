# m3-pointer-alias-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-pointer-alias-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M3; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md):

> Raw regression and canonical comparison: `results/m3-pointer-alias-20261005/`.
> This static correction claims no new execution or unified running gain.
> Latest real four-vCPU migration evidence remains
> `results/m3-tag-contract-20261005/kvm/`: 16 live buffers and normal/fault
> rollback. Arena compatibility provides isolation, not graph verification.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-pointer-alias-20261005/before-tests.log`: AssertionError: writer_overlap
- `m3-pointer-alias-20261005/discovery-summary.json`: member_functions_per_component.struct:trace_event_raw_bpf_xdp_link_attach_failed=2
- `m3-pointer-alias-20261005/discovery-summary.json`: member_functions_per_component.struct:acpi_gpe_block_status_context=1
- `m3-pointer-alias-20261005/discovery-summary.json`: member_functions_per_component.struct:cyclecounter=5
- `m3-pointer-alias-20261005/discovery-summary.json`: member_functions_per_component.struct:trace_event_raw_mm_vmscan_kswapd_reclaim_fail=2
- `m3-pointer-alias-20261005/discovery-summary.json`: member_functions_per_component.struct:trace_event_raw_percpu_alloc_percpu_fail=2
- `m3-pointer-alias-20261005/discovery-summary.json`: member_functions_per_component.struct:ucounts=7

The extract contains 2,153 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m3-pointer-alias-20261005.tar.gz.001.csv](m3-pointer-alias-20261005.tar.gz.001.csv).
