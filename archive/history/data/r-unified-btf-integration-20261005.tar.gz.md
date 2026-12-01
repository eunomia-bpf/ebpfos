# r-unified-btf-integration-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-btf-integration-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/UNIFIED.md](../../../docs/history/runtime-before-end-state/UNIFIED.md):

> The freshly prepared native recipe uses ten plugins from `bf682ddf`, including
> V's committed BTF pass. Two host emission tests verify repaired import BTF in
> the actual emitted object, unchanged instruction sections, and cut-input
> preservation on recovery failure. Nine orchestration, four scalar-slot and
> three guest-command tests also pass. Raw preparation/configuration and tests:
> `results/r-unified-btf-integration-20261005/`. This is compiler integration,
> not a new canonical build, verifier admission or KVM result. The full native
> baseline remains 778 objects and generalized slot execution awaits S/I.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `r-unified-btf-integration-20261005/orchestration-tests.log`: ..{"cohort": 2, "entry_ready": 1, "entry_failures": {"source_definition_missing": 1}, "built": null, "accepted": null, "loaded": null, "running": null, "compiled_calls": null, "fallbacks": null, "note": "Host LLVM entry diagnostic only; no BPF codegen or guest run."}
- `r-unified-btf-integration-20261005/prepared-config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `r-unified-btf-integration-20261005/prepared-config.json`: pre_entry_steps[0].passes=ebpfos-btf-types,verify
- `r-unified-btf-integration-20261005/prepared-config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `r-unified-btf-integration-20261005/prepared-config.json`: steps[2].passes=ebpfos-btf-types,verify
- `r-unified-btf-integration-20261005/prepared-config.json`: steps[3].passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,ebpfos-lower-const-tables,internalize,globaldce,verify

The extract contains 49 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 18 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-btf-integration-20261005.tar.gz.001.csv](r-unified-btf-integration-20261005.tar.gz.001.csv).
