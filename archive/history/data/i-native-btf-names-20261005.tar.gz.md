# i-native-btf-names-20261005.tar.gz

Recorded 2026-10-10 from `results/i-native-btf-names-20261005.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 2,166,784 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md](../../../docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md):

> Pending callback-naming experiments were reverted on the task switch. Their
> completed host diagnostics and interrupted native build remain archived in
> `results/i-native-btf-names-20261005.tar.gz`; no complete kernel or cohort
> execution is claimed. The existing committed source/native address resolver
> is included in R's new round. All **5,232** address-taken local definitions
> resolve, adding **69** aliases, with **zero unavailable identities**. All 44
> former address link failures clear link; **six emit BPF / 38 fail later
> codegen**. The new compiler build has zero link failures. A separate libbpf
> call-relocation failure remains at load time. Candidate inventory: **217
> sites / 141 roots**, range **0..807**, median **15**, **15 static-call / 96
> ops-field / 106 type-only sites**. No candidate is removed to evade an
> unsupported ABI.

Recorded command/input/tool observations:

- `i-native-btf-names-20261005/cohort/13362-codegen.log`: !590188 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !590189, retainedTypes: !590190, globals: !590220, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `i-native-btf-names-20261005/orchestration-tests.log`: ERROR: test_data_emission_and_authoritative_ids_reach_build (runtime.test_unified_koperations.KoperationTest.test_data_emission_and_authoritative_ids_reach_build)
- `i-native-btf-names-20261005/orchestration-tests.log`: subprocess.CalledProcessError: Command '['opt', '-load-pass-plugin=/workspaces/repository/.build/r-unified/lowering/lifter.so', '-passes=p-x86-koperation-data,verify', '-disable-output', '/tmp/r-unified-8378yr0n/source.bc']' returned non-zero exit status 1.
- `i-native-btf-names-20261005/dispatch-tests.log`: PASS static call: live key changed target; installed set excludes unrelated same-type function; null faults
- `i-native-btf-names-20261005/dispatch-tests.log`: PASS extracted transitive static adapter: relay follows live target and propagates fault
- `i-native-btf-names-20261005/dispatch-tests.log`: PASS selected live keys: union of installed target sets; each selected key supplies its current pointer
- `i-native-btf-names-20261005/cohort/6735-5.log`: indirect_target	__SCT__x86_pmu_start_scheduling	hw_failure_emergency_action_func	native_import
- `i-native-btf-names-20261005/cohort/6735-5.log`: indirect_target	__SCT__x86_pmu_stop_scheduling	error	native_import
- `i-native-btf-names-20261005/cohort/6735-5.log`: indirect_target	__SCT__x86_pmu_stop_scheduling	hw_failure_emergency_action_func	native_import

The extract contains 8,737 observation/field/table rows from 16 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 317 regular files and read 172 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-native-btf-names-20261005.tar.gz.001.csv](i-native-btf-names-20261005.tar.gz.001.csv), [i-native-btf-names-20261005.tar.gz.002.csv](i-native-btf-names-20261005.tar.gz.002.csv).
