# lk-cpp-entries-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-entries-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 802,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **Compiled-entry handoff (2026-10-05):** `link.cpp --manifest ... --component ID
> --compiled-entries --input with-entries.bc --out component.bc --graph calls.tsv
> --entries-out entries.tsv` consumes R's `ebpfos.route.entry` metadata directly.
> The manifest export set selects existing compiled entries; an absent export
> entry is refused. Internal members need no standalone entry. Bodies and native
> entry ABI/sections are retained, and stale named entry metadata is removed.
> The C++ entry table replaces Python IR/name extraction. Actual R-plugin host
> controls and BPF ELF body/linkage checks pass; raw `results/lk-cpp-entries-20261005/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `lk-cpp-entries-20261005/test-entries.log`: LK_CPP_ENTRIES_HOST_PASS two compiled exports, one LLVM/BPF ELF shared body, ABI preserved, stale metadata removed
- `lk-cpp-entries-20261005/test-plan.log`: LK_CPP_PLAN_HOST_PASS typed bindings, refusals, SCC order, members, counted-native separation
- `lk-cpp-entries-20261005/plan.json.gz`: ambiguous_members.put_ucounts[0]=struct:hlist_nulls_node
- `lk-cpp-entries-20261005/plan.json.gz`: summary.per_function_admitted=140
- `lk-cpp-entries-20261005/test-image.log`: LK_CPP_IMAGE_HOST_PASS binary BTF match, stale prototype/interface/shared layout and bool encoding refusals, IDs ignored
- `lk-cpp-entries-20261005/test-link.log`: LK_LINK_HOST_PASS

The extract contains 12,134 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-entries-20261005.tar.gz.001.csv](lk-cpp-entries-20261005.tar.gz.001.csv), [lk-cpp-entries-20261005.tar.gz.002.csv](lk-cpp-entries-20261005.tar.gz.002.csv).
