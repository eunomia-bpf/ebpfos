# lk-map-exports-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-map-exports-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 774,144 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Actual d93/#7 four-vCPU KVM loads **2 programs / 2 fixture members**, global
> 2/static 0, duplication 1.0, scope joins 0, verification **195 us** total,
> object-load wall **3.207 ms**. Host pointer contract, C++ planner and collection
> controls pass. Raw `results/lk-map-exports-20261005/`. **Call costs unmeasured /
> BusyBox composed 0**; no source invocation/publication and no cohort gain.
> Current 1,028-function end-to-end running remains unmeasured. This closes LK's
> copy of the map-retention bug; I owns the recorded nine missing-BTF publisher
> failures. No removed producer restored/called, no source/IR parser or ELF patch.

Recorded command/input/tool observations:

- `lk-map-exports-20261005/host/commands.log`: COMMAND clang -target bpf -O1 -g -emit-llvm -c /workspaces/repository/.build/lk-component-linker/map-exports/source.c -o /workspaces/repository/.build/lk-component-linker/map-exports/source.bc
- `lk-map-exports-20261005/host/commands.log`: COMMAND /workspaces/repository/.build/lk-component-linker/map-exports/before-link --input /workspaces/repository/.build/lk-component-linker/map-exports/source.bc --members /workspaces/repository/.build/lk-component-linker/map-exports/members.txt --entry first_entry --entry second_entry --out /workspaces/repository/.build/lk-component-linker/map-exports/before.bc --graph /workspaces/repository/results/lk-map-exports-20261005/host/before-calls.tsv --layout /workspaces/repository/results/lk-map-exports-20261005/host/before-layout.tsv
- `lk-map-exports-20261005/host/commands.log`: LK_SCOPE_JOINS instances=0 analysis=explicit-kfunc-placement-only

Observed results (source statements, including failed attempts):

- `lk-map-exports-20261005/collection/commands.log`: linked collection import refused: foo: loading image BTF function type mismatch or unavailable
- `lk-map-exports-20261005/kvm/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `lk-map-exports-20261005/host/before-calls.tsv`: rows=4
- `lk-map-exports-20261005/host/before-calls.tsv`: counts.kind.indirect_or_machine=2
- `lk-map-exports-20261005/host/before-calls.tsv`: counts.kind.compiled_direct=2
- `lk-map-exports-20261005/pointer/calls.tsv`: counts.kind.compiled_direct=4
- `lk-map-exports-20261005/pointer/calls.tsv`: counts.kind.indirect_or_machine=1
- `lk-map-exports-20261005/pointer/calls.tsv`: counts.kind.import_boundary=2

The extract contains 6,385 observation/field/table rows from 28 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 77 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-map-exports-20261005.tar.gz.001.csv](lk-map-exports-20261005.tar.gz.001.csv).
