# r-unified-native-handoff-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-native-handoff-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/UNIFIED.md](../../../docs/history/runtime-before-end-state/UNIFIED.md):

> The compiler baseline remains the complete **778-object native ABI round**
> in `results/r-unified-preserved-20261005/`; the 60-object context/u32 round
> below is a narrower interface diagnostic. Preparation now records
> `entry_mode` in its configuration, so the runner can reject an incompatible
> native ABI build before dispatch. At C++ snapshot `8accc2a8`, the executable
> pass still excludes pointer arguments and results wider than 32 bits.
> S's generalized BTF marshaller requires the matching C++ context entry,
> native call-site bindings and fault integration before the next cohort guest.
> Nine host orchestration tests and four narrow-slot regressions pass against
> the freshly prepared plugins; raw preparation/configuration and test results
> are in `results/r-unified-native-handoff-20261005/`. This preparation is not
> a new cohort build or a KVM measurement.
> The entry-report handoff also passes these tests plus three host guest-command
> tests; raw `results/r-unified-entry-reports-20261005/`. The scalar fixture
> checks the actual C++ role/context/result report and stale-report removal.
> This does not extend the committed pass's interface or change cohort counts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `r-unified-native-handoff-20261005/orchestration-tests.log`: ..{"cohort": 2, "entry_ready": 1, "entry_failures": {"source_definition_missing": 1}, "built": null, "accepted": null, "loaded": null, "running": null, "compiled_calls": null, "fallbacks": null, "note": "Host LLVM entry diagnostic only; no BPF codegen or guest run."}
- `r-unified-native-handoff-20261005/compiler-config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `r-unified-native-handoff-20261005/compiler-config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `r-unified-native-handoff-20261005/compiler-config.json`: steps[1].passes=ebpfos-indirect-dispatch,verify
- `r-unified-native-handoff-20261005/compiler-config.json`: steps[2].passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,ebpfos-lower-const-tables,internalize,globaldce,verify

The extract contains 54 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 14 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-native-handoff-20261005.tar.gz.001.csv](r-unified-native-handoff-20261005.tar.gz.001.csv).
