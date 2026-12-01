# sc-absent-callbacks-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-absent-callbacks-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/ABSENT-CALLBACKS-20261011.md](../../archive/experiments/sc-static-calls/ABSENT-CALLBACKS-20261011.md):

> Key CSV. Raw
> `results/sc-absent-callbacks-20261011/`, compressed after publication as
> `results/sc-absent-callbacks-20261011.tar.gz`: frozen compiler, selected units,
> queries, exact recipe, final outputs and initial failed controls. LLVM cleanup
> initially erased an unguarded NULL call as undefined behavior; the repaired
> reachability check refuses it. Initial control-build and instruction-count
> diagnostic failures are retained. Canonical IR/BTF/images are referenced in place.

Recorded command/input/tool observations:

- `sc-absent-callbacks-20261011/static-tests/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-null-callback-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/.build/sc-null-callback-20261011/static-tests/lowered.bc -disable-output
- `sc-absent-callbacks-20261011/static-tests/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-null-callback-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/.build/sc-null-callback-20261011/static-tests/lowered.bc -disable-output
- `sc-absent-callbacks-20261011/static-tests/field-selection-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-null-callback-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/.build/sc-null-callback-20261011/static-tests/fields-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-absent-callbacks-20261011/ABSENT-CALLBACKS-20261011.md`: queries, exact recipe, final outputs and initial failed controls. LLVM cleanup
- `sc-absent-callbacks-20261011/callback-controls.log`: callback-values: .build/sc-null-callback-20261011/compiler/tools/componentizer/indirect_calls/test_callback_values.cpp:173: void checkAbsentCallbackControls(const char *): Assertion `bool(pass.absentCallbackInlined)==expected' failed.
- `sc-absent-callbacks-20261011/ABSENT-CALLBACKS-20261011.md`: | Rule | Functions newly admitted | Differential test |
- `sc-absent-callbacks-20261011/ABSENT-CALLBACKS-20261011.md`: | Partially evaluate a literal NULL callback in the actual helper body before ordinary inlining | Pending WK; `cpupri_find` loses its unresolved `cpupri_find_fitness` dependency | Twelve new compiler controls and both existing suites pass; KVM differential pending |
- `sc-absent-callbacks-20261011/ABSENT-CALLBACKS-20261011.md`: The C++ pass preserves the exact IR ABI in a temporary copy. Source constant
- `sc-absent-callbacks-20261011/wk-selected-before.json`: [1].row.admitted=false
- `sc-absent-callbacks-20261011/wk-selected-before.json`: [1].row.own_body_admitted=false
- `sc-absent-callbacks-20261011/wk-selected-before.json`: [1].row.own_body_verdict=not_compiled

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,190 regular files and read 409 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-absent-callbacks-20261011/compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-absent-callbacks-20261011/compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-absent-callbacks-20261011/prepared-final.json: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [sc-absent-callbacks-20261011.tar.gz.001.csv](sc-absent-callbacks-20261011.tar.gz.001.csv), [sc-absent-callbacks-20261011.tar.gz.002.csv](sc-absent-callbacks-20261011.tar.gz.002.csv), [sc-absent-callbacks-20261011.tar.gz.003.csv](sc-absent-callbacks-20261011.tar.gz.003.csv), [sc-absent-callbacks-20261011.tar.gz.004.csv](sc-absent-callbacks-20261011.tar.gz.004.csv), [sc-absent-callbacks-20261011.tar.gz.005.csv](sc-absent-callbacks-20261011.tar.gz.005.csv), [sc-absent-callbacks-20261011.tar.gz.006.csv](sc-absent-callbacks-20261011.tar.gz.006.csv), [sc-absent-callbacks-20261011.tar.gz.007.csv](sc-absent-callbacks-20261011.tar.gz.007.csv), [sc-absent-callbacks-20261011.tar.gz.008.csv](sc-absent-callbacks-20261011.tar.gz.008.csv), [sc-absent-callbacks-20261011.tar.gz.009.csv](sc-absent-callbacks-20261011.tar.gz.009.csv), [sc-absent-callbacks-20261011.tar.gz.010.csv](sc-absent-callbacks-20261011.tar.gz.010.csv), [sc-absent-callbacks-20261011.tar.gz.011.csv](sc-absent-callbacks-20261011.tar.gz.011.csv), [sc-absent-callbacks-20261011.tar.gz.012.csv](sc-absent-callbacks-20261011.tar.gz.012.csv), [sc-absent-callbacks-20261011.tar.gz.013.csv](sc-absent-callbacks-20261011.tar.gz.013.csv), [sc-absent-callbacks-20261011.tar.gz.014.csv](sc-absent-callbacks-20261011.tar.gz.014.csv), [sc-absent-callbacks-20261011.tar.gz.015.csv](sc-absent-callbacks-20261011.tar.gz.015.csv), [sc-absent-callbacks-20261011.tar.gz.016.csv](sc-absent-callbacks-20261011.tar.gz.016.csv), [sc-absent-callbacks-20261011.tar.gz.017.csv](sc-absent-callbacks-20261011.tar.gz.017.csv), [sc-absent-callbacks-20261011.tar.gz.018.csv](sc-absent-callbacks-20261011.tar.gz.018.csv).
