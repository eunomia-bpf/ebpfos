# lk-cpp-unified-tsv-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-unified-tsv-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 65,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/M2 unified census handoff (2026-10-05):** C++ consumes `compiler_emitted`
> when present. This corrects R's recorded c58 compiler count **787 -> 743**;
> 44 compiler-side `link` failures had been counted as emitted objects. Actual
> ELF relocation failures with `compiler_emitted=1` remain counted. Empty fields
> for pending builds stay unmeasured. Legacy tables still use stage inference;
> contract bindings, membership, admission facts and SCC order are unchanged.
> Recorded-table controls match R **743/10**, I c58 **766/10**, and current
> 1,020-root compatibility projection **146/13 raw**, with 12 pending builds.
> The last includes the already reported invalid stale INVLPG descriptor case;
> it is not valid source execution or a gain. Raw
> `results/lk-cpp-unified-tsv-20261005/`. **New loads/admissions 0/0 / costs
> unmeasured / linked BusyBox composed 0**; R/I c58 recorded composed remains
> 10/1,016 and current canonical running remains unmeasured. No deleted producer
> restored/called. General L1 import emission/full linked publication remain open.

Recorded command/input/tool observations:

- `lk-cpp-unified-tsv-20261005/cut/commands.log`: COMMAND clang -g -O1 -emit-llvm -c /tmp/lk-cut-components-9jg80i18/source.c -o /tmp/lk-cut-components-9jg80i18/source.bc
- `lk-cpp-unified-tsv-20261005/cut/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-cut-components-9jg80i18/source.c -o /tmp/lk-cut-components-9jg80i18/image.o
- `lk-cpp-unified-tsv-20261005/cut/commands.log`: COMMAND pahole -J /tmp/lk-cut-components-9jg80i18/image.o

Observed results (source statements, including failed attempts):

- `lk-cpp-unified-tsv-20261005/inputs/r-c58.tsv`: counts.first_failure_stage.load=371
- `lk-cpp-unified-tsv-20261005/inputs/r-c58.tsv`: counts.first_failure_stage.codegen=151
- `lk-cpp-unified-tsv-20261005/cut.log`: LK_CUT_COMPONENTS_HOST_PASS actual native-cut graph, complete source group, native boundary, image BTF exports, unified admission selection, M3 membership retention; KVM unmeasured
- `lk-cpp-unified-tsv-20261005/before-r-plan.json`: summary.per_function_admitted=10
- `lk-cpp-unified-tsv-20261005/initial-empty-emission-refusal.log`: invalid compiler_emitted coverage value:
- `lk-cpp-unified-tsv-20261005/cut/plan.json`: summary.per_function_admitted=2
- `lk-cpp-unified-tsv-20261005/planner/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-cpp-unified-tsv-20261005/planner/private-copy-plan.json`: summary.per_function_admitted=2

The extract contains 752 observation/field/table rows from 16 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 26 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-unified-tsv-20261005.tar.gz.001.csv](lk-cpp-unified-tsv-20261005.tar.gz.001.csv).
