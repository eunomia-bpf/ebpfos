# lk-native-context-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-native-context-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 430,080 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Raw `results/lk-native-context-20261005/`; reusable objects/pairs are under
> `.build/lk-component-linker/native-context/`. **Per-call costs unmeasured /
> fixture composed 1 / linked BusyBox composed 0**, no cohort gain. The image
> is the retained I/S #59 diagnostic, not current d93; its 1,028-function running
> count remains unmeasured. The general L1 import-emission connection remains
> open. No removed generator restored/called; Python remains orchestration/tests.

Recorded command/input/tool observations:

- `lk-native-context-20261005/host/commands.log`: COMMAND clang -O1 -g -emit-llvm -c /workspaces/repository/.build/lk-component-linker/native-context/host/source.c -o /workspaces/repository/.build/lk-component-linker/native-context/host/source.bc
- `lk-native-context-20261005/host/commands.log`: COMMAND clang -O1 -g -c /workspaces/repository/.build/lk-component-linker/native-context/host/source.c -o /workspaces/repository/.build/lk-component-linker/native-context/host/image.o
- `lk-native-context-20261005/host/commands.log`: COMMAND pahole -J /workspaces/repository/.build/lk-component-linker/native-context/host/image.o

Observed results (source statements, including failed attempts):

- `lk-native-context-20261005/initial-driver-config/summary.json`: reason=LLVM ERROR: native_globals_require_matching_image
- `lk-native-context-20261005/initial-driver-config/inventory.log`: LLVM ERROR: native_globals_require_matching_image
- `lk-native-context-20261005/pointer-run.log`: LK_POINTER_UNITS_HOST_PASS actual C++ pointer/scalar units, private pointer helper and source, retained BTF map, unchanged image/manifest contracts; KVM unmeasured
- `lk-native-context-20261005/initial-driver-config/compiler-config.json`: pre_entry_steps[0].passes=p-x86-lower,verify
- `lk-native-context-20261005/initial-driver-config/compiler-config.json`: entry_steps[0].passes=ebpfos-route-publish-entry,verify
- `lk-native-context-20261005/pointer/calls.tsv`: counts.kind.compiled_direct=4
- `lk-native-context-20261005/pointer/calls.tsv`: counts.kind.indirect_or_machine=1
- `lk-native-context-20261005/pointer/calls.tsv`: counts.kind.import_boundary=2

The extract contains 2,363 observation/field/table rows from 103 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 198 regular files and read 174 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-native-context-20261005.tar.gz.001.csv](lk-native-context-20261005.tar.gz.001.csv).
