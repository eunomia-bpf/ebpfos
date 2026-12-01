# lk-cpp-import-effects-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-import-effects-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 24,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Import ABI/refusal, counted-native separation and aggregate-unit controls pass.
> Raw `results/lk-cpp-import-effects-20261005/`; an intermediate test output path
> overwrote its input and invalidated its native-control setup, corrected in final/.
> No removed generator restored/called. The obsolete LK diagnostic kernel source/
> build (2.1 GB) was deleted; its recorded results remain. No new KVM loads,
> admissions or costs; full linked canonical composed count remains unmeasured.
> Latest retained scalar fixture: 2 active/6 cumulative programs, 3 admitted global
> members (0 static), duplication 4/3; body-inclusive native/owned/borrowed costs
> 2.77/18.75/18.48 ns, BusyBox composed 0.

Recorded command/input/tool observations:

- `lk-cpp-import-effects-20261005/before/commands.log`: COMMAND clang -g -O0 -Xclang -disable-O0-optnone -emit-llvm -c /tmp/lk-import-effects-05pea1hx/source.c -o /tmp/lk-import-effects-05pea1hx/source.bc
- `lk-cpp-import-effects-20261005/before/commands.log`: /tmp/lk-import-effects-05pea1hx/source.c:5:5: warning: ignoring return value of function declared with const attribute [-Wunused-value]
- `lk-cpp-import-effects-20261005/before/commands.log`: 5 |     middle(x);

Observed results (source statements, including failed attempts):

- `lk-cpp-import-effects-20261005/unit-controls/fields-refusal.log`: component unit ABI mismatch: shared
- `lk-cpp-import-effects-20261005/unit-controls/packed-refusal.log`: component unit ABI mismatch: shared
- `lk-cpp-import-effects-20261005/before/source-before.tsv`: rows=3
- `lk-cpp-import-effects-20261005/before/source-before.tsv`: counts.kind.component_entry_pending=1
- `lk-cpp-import-effects-20261005/before/source-before.tsv`: counts.kind.compiled_direct=2
- `lk-cpp-import-effects-20261005/final/native-after.tsv`: rows=2
- `lk-cpp-import-effects-20261005/final/native-after.tsv`: counts.kind.import_boundary=1
- `lk-cpp-import-effects-20261005/final/native-after.tsv`: counts.kind.compiled_direct=1

The extract contains 713 observation/field/table rows from 21 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 74 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-import-effects-20261005.tar.gz.001.csv](lk-cpp-import-effects-20261005.tar.gz.001.csv).
