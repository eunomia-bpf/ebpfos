# lk-cpp-image-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-image-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 802,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Loading-image follow-up: add `--image-btf matching-vmlinux` to C++ planning
> and extraction. M3's `BtfModel`/libbpf binary API supplies actual prototypes
> and layout hashes; otherwise resolved imports with stale signature/interface/
> shared-state layouts become refusals. Numeric BTF IDs are ignored. All **5,238**
> retained #15-image bindings match; stale-layout/return-width/bool-encoding
> controls pass. Raw `results/lk-cpp-image-20261005/`. This checks the supplied
> image's BTF, not loaded-program BTF or admission. Remaining Python package
> planning is obsolete and is not invoked by this path.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `lk-cpp-image-20261005/image-plan.json.gz`: ambiguous_members.put_ucounts[0]=struct:hlist_nulls_node
- `lk-cpp-image-20261005/image-plan.json.gz`: ambiguous_members.put_ucounts[1]=struct:ucounts
- `lk-cpp-image-20261005/image-plan.json.gz`: ambiguous_members.serial8250_modem_status[0]=struct:uart_8250_port
- `lk-cpp-image-20261005/test-plan.log`: LK_CPP_PLAN_HOST_PASS typed bindings, refusals, SCC order, members, counted-native separation
- `lk-cpp-image-20261005/test-image.log`: LK_CPP_IMAGE_HOST_PASS binary BTF match, stale prototype/interface/shared layout and bool encoding refusals, IDs ignored
- `lk-cpp-image-20261005/test-link.log`: LK_LINK_HOST_PASS

The extract contains 12,136 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-image-20261005.tar.gz.001.csv](lk-cpp-image-20261005.tar.gz.001.csv), [lk-cpp-image-20261005.tar.gz.002.csv](lk-cpp-image-20261005.tar.gz.002.csv).
