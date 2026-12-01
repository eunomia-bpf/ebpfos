# m2-unified-slot-form-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-slot-form-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 65,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The scalar-slot report snapshots find **0/82** removed paths present:
> `results/m2-unified-slot-form-20261005/{python-start,i-scalar-slot/report/python}/`.
> R's new `entry_steps` and final validator selection invoke C++ LLVM passes;
> they do not construct source or IR in Python. The measurement groups C++
> error-message codes only and preserves the original diagnostics. No removed
> generator is restored, copied or invoked for the entry-profile comparison.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-unified-slot-form-20261005/i-scalar-slot/RECIPE.md`: wider than the current context/u32 interface fail explicitly.
- `m2-unified-slot-form-20261005/i-scalar-slot/outcomes.tsv`: counts.first_failure_stage.slot=896
- `m2-unified-slot-form-20261005/i-scalar-slot/config.json`: steps[0].passes=ebpfos-route-slot-program,verify
- `m2-unified-slot-form-20261005/i-scalar-slot/config.json`: steps[1].passes=u-section-conventions,verify
- `m2-unified-slot-form-20261005/i-scalar-slot/config.json`: steps[2].passes=u-machine-imports,verify
- `m2-unified-slot-form-20261005/comparison.log`: "slot_result_not_u32_or_void": 224,
- `m2-unified-slot-form-20261005/comparison.log`: "slot_result_btf_not_scalar": 1
- `m2-unified-slot-form-20261005/python-start/restored.tsv`: rows=0

The extract contains 6,985 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 15 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-slot-form-20261005.tar.gz.001.csv](m2-unified-slot-form-20261005.tar.gz.001.csv).
