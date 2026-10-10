# sc-private-callback-dependencies-20261009.tar.gz

Recorded 2026-10-10 from `results/sc-private-callback-dependencies-20261009.tar.gz`. Run date 2026-10-09 (name); lane SC; stored allocation 3,768,320 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-sc-static-calls-rounds.md](../../../docs/history/2026-10-10-sc-static-calls-rounds.md):

> Raw ranking: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`).
> Target replay: `results/sc-hub-verdicts-20261010.tar.gz`
> (`bindings.json`, `verdicts.json`, `hubs.json`, `checks.json`, `check.py`).
> Source checks: `results/sc-integer-address-erasure-20261010.tar.gz`
> (numeric address-origin repair; all 804 focused rows unchanged);
> `results/sc-array-index-effects-20261010.tar.gz`;
> `results/sc-indexed-code-erasure-20261010.tar.gz`;
> `results/sc-array-member-effects-20261010.tar.gz`.
> Earlier immutable-array specialization and compiler controls: STATUS.md,
> `results/sc-private-callback-dependencies-20261009.tar.gz`.

Recorded command/input/tool observations:

- `sc-private-callback-dependencies-20261009/final-static-suite/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-private-callback-dependencies-20261009/final.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-private-callback-dependencies-20261009/final-static-suite/lowered.bc -disable-output
- `sc-private-callback-dependencies-20261009/final-static-suite/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-private-callback-dependencies-20261009/final.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-private-callback-dependencies-20261009/final-static-suite/lowered.bc -disable-output
- `sc-private-callback-dependencies-20261009/final-static-suite/field-selection-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-private-callback-dependencies-20261009/final.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-private-callback-dependencies-20261009/final-static-suite/fields-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-private-callback-dependencies-20261009/controls/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-private-callback-dependencies-20261009/controls/baseline-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-private-callback-dependencies-20261009/controls/argument_taken_fixture-bindings.json`: write_effects.unattributed_by_reason.opaque_indirect_memory_effect=7
- `sc-private-callback-dependencies-20261009/manifest.json`: core-array-errors.log=696bc39e788bfdbab70edee2509dcb55ed89d2274ebb6e4593f4b7c62b1bffce
- `sc-private-callback-dependencies-20261009/manifest.json`: baseline/static_calls/pass.cpp=56145f27981f741da52d1572c5ddd4d6f06df10544cbd7a12e83145f20330446
- `sc-private-callback-dependencies-20261009/manifest.json`: final/tools/componentizer/static_calls/pass.cpp=1c05e8cb93e33036be7a0a19d2796637ea7abe73c8432eb6d95814e23f8eb5c1

The extract contains 37,978 observation/field/table rows from 111 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 447 regular files and read 129 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [sc-private-callback-dependencies-20261009.tar.gz.001.csv](sc-private-callback-dependencies-20261009.tar.gz.001.csv), [sc-private-callback-dependencies-20261009.tar.gz.002.csv](sc-private-callback-dependencies-20261009.tar.gz.002.csv), [sc-private-callback-dependencies-20261009.tar.gz.003.csv](sc-private-callback-dependencies-20261009.tar.gz.003.csv), [sc-private-callback-dependencies-20261009.tar.gz.004.csv](sc-private-callback-dependencies-20261009.tar.gz.004.csv), [sc-private-callback-dependencies-20261009.tar.gz.005.csv](sc-private-callback-dependencies-20261009.tar.gz.005.csv), [sc-private-callback-dependencies-20261009.tar.gz.006.csv](sc-private-callback-dependencies-20261009.tar.gz.006.csv).
