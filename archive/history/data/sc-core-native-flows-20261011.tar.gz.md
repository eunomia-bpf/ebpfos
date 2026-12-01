# sc-core-native-flows-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-native-flows-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/FINITE-FIELD-POINTEES-20261011.md](../../archive/experiments/sc-static-calls/FINITE-FIELD-POINTEES-20261011.md):

> Key CSV. Frozen C++ sources, paired
> queries and compiler controls: `results/sc-core-native-flows-20261011/`,
> compressed after publication to `results/sc-core-native-flows-20261011.tar.gz`.
> LLVM/Clang 18.1.3; canonical IR/BTF and WK inputs read in place. No image run
> or execution fixture; WK owns the next full-run acceptance measurement.

Recorded command/input/tool observations:

- `sc-core-native-flows-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-native-flows-20261011/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-native-flows-20261011/static-controls/lowered.bc -disable-output
- `sc-core-native-flows-20261011/static-controls/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-native-flows-20261011/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-native-flows-20261011/static-controls/lowered.bc -disable-output
- `sc-core-native-flows-20261011/static-controls/field-selection-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-native-flows-20261011/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-native-flows-20261011/static-controls/fields-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-core-native-flows-20261011/indirect-controls/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-core-native-flows-20261011/indirect-controls.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-core-native-flows-20261011/build-plugin.log`: In file included from results/sc-core-native-flows-20261011/source/tools/componentizer/static_calls/pass.cpp:6:
- `sc-core-native-flows-20261011/build-plugin.log`: In file included from results/sc-core-native-flows-20261011/source/tools/componentizer/static_calls/pass.cpp:11:
- `sc-core-native-flows-20261011/build-plugin.log`: results/sc-core-native-flows-20261011/source/tools/componentizer/static_calls/pass.cpp:209:66: warning: missing field 'writers' initializer [-Wmissing-field-initializers]
- `sc-core-native-flows-20261011/static-controls.log`: Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass
- `sc-core-native-flows-20261011/static-controls.log`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-core-native-flows-20261011/static-controls.log`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,237 regular files and read 186 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-core-native-flows-20261011.tar.gz.001.csv](sc-core-native-flows-20261011.tar.gz.001.csv), [sc-core-native-flows-20261011.tar.gz.002.csv](sc-core-native-flows-20261011.tar.gz.002.csv), [sc-core-native-flows-20261011.tar.gz.003.csv](sc-core-native-flows-20261011.tar.gz.003.csv), [sc-core-native-flows-20261011.tar.gz.004.csv](sc-core-native-flows-20261011.tar.gz.004.csv), [sc-core-native-flows-20261011.tar.gz.005.csv](sc-core-native-flows-20261011.tar.gz.005.csv), [sc-core-native-flows-20261011.tar.gz.006.csv](sc-core-native-flows-20261011.tar.gz.006.csv), [sc-core-native-flows-20261011.tar.gz.007.csv](sc-core-native-flows-20261011.tar.gz.007.csv), [sc-core-native-flows-20261011.tar.gz.008.csv](sc-core-native-flows-20261011.tar.gz.008.csv), [sc-core-native-flows-20261011.tar.gz.009.csv](sc-core-native-flows-20261011.tar.gz.009.csv), [sc-core-native-flows-20261011.tar.gz.010.csv](sc-core-native-flows-20261011.tar.gz.010.csv).
