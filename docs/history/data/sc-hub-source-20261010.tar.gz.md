# sc-hub-source-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-hub-source-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC; stored allocation 548,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/sc-static-calls/PRIORITY.md](../../../experiments/sc-static-calls/PRIORITY.md):

> Two RCU callback stores in the tracepoint registration writer now resolve to
> `struct callback_head.func`, with compatible target prototypes; eight other
> stores are unchanged. The type walk follows the first flexible-tail record
> without inferring capacity. Raw: `results/sc-hub-source-20261010.tar.gz`
> (`delta.json`, `summary.json`, controls). Both leading bindings remain open;
> no predicted immediate gain, WK acceptance and KVM differential pending.
> Earlier local-address repair: `results/sc-key-escape-20261010.tar.gz` (two of
> 67 hub rows changed; 804 core rows unchanged). APIC's external key's visible
> users do not prove exclusivity.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-hub-source-20261010/wk-status.md`: | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
- `sc-hub-source-20261010/wk-status.md`: | offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 110 | V |
- `sc-hub-source-20261010/files.json`: baseline/tools/componentizer/static_calls/pass.cpp.bytes=115515
- `sc-hub-source-20261010/files.json`: baseline/tools/componentizer/static_calls/pass.cpp.sha256=fee4885b93f6feaa0b6609dd4b0fc058b075d03996287937117ec70b69c1ae78
- `sc-hub-source-20261010/files.json`: candidate/tools/componentizer/static_calls/pass.cpp.bytes=116561
- `sc-hub-source-20261010/wk-status.md`: | linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 63 | V |
- `sc-hub-source-20261010/wk-status.md`: U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T001808Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.
- `sc-hub-source-20261010/wk-status.md`: Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores). Single-pass loop-rule timing queued after initial cache population.

The extract contains 653 observation/field/table rows from 21 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 186 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [sc-hub-source-20261010.tar.gz.001.csv](sc-hub-source-20261010.tar.gz.001.csv).
