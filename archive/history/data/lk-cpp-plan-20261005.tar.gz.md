# lk-cpp-plan-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-plan-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 4,227,072 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **Current C++ handoff (2026-10-05, after `bf36c005` / `c2f61029`):**
> link interface, raw
> `results/lk-cpp-plan-20261005/`. `link.cpp --manifest ... --coverage ...
> --plan-out ...` replaces the removed Python planner; `--component ID` selects
> all manifest members for LLVM extraction. Host controls and full 1,031-row
> plan parity pass. No new KVM run, direct-entry admission or R count gain.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `lk-cpp-plan-20261005/previous-manifest.json.gz`: summary.member_functions_per_component.struct:trace_event_raw_percpu_alloc_percpu_fail=4
- `lk-cpp-plan-20261005/previous-manifest.json.gz`: type_versions.trace_event_data_offsets_bpf_xdp_link_attach_failed[0].btf_id=46379
- `lk-cpp-plan-20261005/previous-plan.json.gz`: ambiguous_members.put_ucounts[0]=struct:list_head
- `lk-cpp-plan-20261005/previous-plan.json.gz`: ambiguous_members.put_ucounts[1]=struct:ucounts
- `lk-cpp-plan-20261005/previous-plan.json.gz`: ambiguous_members.serial8250_modem_status[0]=struct:uart_8250_port
- `lk-cpp-plan-20261005/previous-manifest.json.gz`: type_versions.ucounts[1].size=152
- `lk-cpp-plan-20261005/previous-manifest.json.gz`: type_versions.ucounts[1].version=4b067a386fbae4f424b67ee96b51726c17bddb96bc1c6ed68f9419a6ccd0b75b
- `lk-cpp-plan-20261005/test-link.log`: LK_LINK_HOST_PASS

The extract contains 172,837 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-plan-20261005.tar.gz.001.csv](lk-cpp-plan-20261005.tar.gz.001.csv), [lk-cpp-plan-20261005.tar.gz.002.csv](lk-cpp-plan-20261005.tar.gz.002.csv), [lk-cpp-plan-20261005.tar.gz.003.csv](lk-cpp-plan-20261005.tar.gz.003.csv), [lk-cpp-plan-20261005.tar.gz.004.csv](lk-cpp-plan-20261005.tar.gz.004.csv), [lk-cpp-plan-20261005.tar.gz.005.csv](lk-cpp-plan-20261005.tar.gz.005.csv), [lk-cpp-plan-20261005.tar.gz.006.csv](lk-cpp-plan-20261005.tar.gz.006.csv), [lk-cpp-plan-20261005.tar.gz.007.csv](lk-cpp-plan-20261005.tar.gz.007.csv), [lk-cpp-plan-20261005.tar.gz.008.csv](lk-cpp-plan-20261005.tar.gz.008.csv), [lk-cpp-plan-20261005.tar.gz.009.csv](lk-cpp-plan-20261005.tar.gz.009.csv), [lk-cpp-plan-20261005.tar.gz.010.csv](lk-cpp-plan-20261005.tar.gz.010.csv), [lk-cpp-plan-20261005.tar.gz.011.csv](lk-cpp-plan-20261005.tar.gz.011.csv), [lk-cpp-plan-20261005.tar.gz.012.csv](lk-cpp-plan-20261005.tar.gz.012.csv), [lk-cpp-plan-20261005.tar.gz.013.csv](lk-cpp-plan-20261005.tar.gz.013.csv), [lk-cpp-plan-20261005.tar.gz.014.csv](lk-cpp-plan-20261005.tar.gz.014.csv), [lk-cpp-plan-20261005.tar.gz.015.csv](lk-cpp-plan-20261005.tar.gz.015.csv), [lk-cpp-plan-20261005.tar.gz.016.csv](lk-cpp-plan-20261005.tar.gz.016.csv), [lk-cpp-plan-20261005.tar.gz.017.csv](lk-cpp-plan-20261005.tar.gz.017.csv), [lk-cpp-plan-20261005.tar.gz.018.csv](lk-cpp-plan-20261005.tar.gz.018.csv), [lk-cpp-plan-20261005.tar.gz.019.csv](lk-cpp-plan-20261005.tar.gz.019.csv), [lk-cpp-plan-20261005.tar.gz.020.csv](lk-cpp-plan-20261005.tar.gz.020.csv), [lk-cpp-plan-20261005.tar.gz.021.csv](lk-cpp-plan-20261005.tar.gz.021.csv).
