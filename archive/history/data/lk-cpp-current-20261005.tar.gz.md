# lk-cpp-current-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-current-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 6,262,784 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/README.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/README.md):

> The linker uses the configuration's matching image BTF directly for native
> function availability; it needs no separately generated native function list.
> The native cut may still use its C++-emitted inventory. The fresh 6506 admission
> subset is retained in `.build/lk-component-linker/current/components.tsv` and
> `results/lk-cpp-current-20261005/`; its five admissions establish no source
> execution or full-cohort result.

Recorded command/input/tool observations:

- `lk-cpp-current-20261005/collection-controls/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-iui9renz/image.c -o /tmp/lk-collection-iui9renz/image.o
- `lk-cpp-current-20261005/collection-controls/commands.log`: COMMAND pahole -J /tmp/lk-collection-iui9renz/image.o
- `lk-cpp-current-20261005/collection-controls/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-iui9renz/image.o --out /tmp/lk-collection-iui9renz/types.json

Observed results (source statements, including failed attempts):

- `lk-cpp-current-20261005/native-catalog-controls/return-abi.log`: component cut import ABI mismatch: foo
- `lk-cpp-current-20261005/collection-controls/commands.log`: linked collection import refused: foo: loading image BTF function type mismatch or unavailable
- `lk-cpp-current-20261005/config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `lk-cpp-current-20261005/config.json`: pre_entry_steps[0].passes=ebpfos-btf-types,verify
- `lk-cpp-current-20261005/config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `lk-cpp-current-20261005/extract-final/whole-0.log`: indirect_candidates	tty_ldisc_failto	2939	2	struct.tty_ldisc_ops:2
- `lk-cpp-current-20261005/extract-final/whole-0.log`: indirect_candidates	input_pass_values	3618	74	type
- `lk-cpp-current-20261005/extract-final/whole-0.log`: indirect_candidates	input_pass_values	3619	74	type

The extract contains 30,144 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 341 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-current-20261005.tar.gz.001.csv](lk-cpp-current-20261005.tar.gz.001.csv), [lk-cpp-current-20261005.tar.gz.002.csv](lk-cpp-current-20261005.tar.gz.002.csv), [lk-cpp-current-20261005.tar.gz.003.csv](lk-cpp-current-20261005.tar.gz.003.csv), [lk-cpp-current-20261005.tar.gz.004.csv](lk-cpp-current-20261005.tar.gz.004.csv).
