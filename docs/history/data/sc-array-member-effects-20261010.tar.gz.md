# sc-array-member-effects-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-array-member-effects-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC; stored allocation 4,374,528 bytes.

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

- `sc-array-member-effects-20261010/static-controls-final/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-array-member-effects-20261010/final.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-array-member-effects-20261010/static-controls-final/lowered.bc -disable-output
- `sc-array-member-effects-20261010/static-controls-final/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-array-member-effects-20261010/final.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-array-member-effects-20261010/static-controls-final/lowered.bc -disable-output
- `sc-array-member-effects-20261010/static-controls-final/field-selection-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-array-member-effects-20261010/final.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-array-member-effects-20261010/static-controls-final/fields-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-array-member-effects-20261010/indirect-controls-final/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-array-member-effects-20261010/projection-only-comparison.json`: failure=Full code-span proof treats zero-length native members as intersecting nonempty fixed record spans
- `sc-array-member-effects-20261010/dependencies.txt`: pass.o: tools/componentizer/static_calls/pass.cpp \
- `sc-array-member-effects-20261010/dependencies.txt`: /usr/lib/llvm-18/include/llvm/Support/Error.h \
- `sc-array-member-effects-20261010/dependencies.txt`: /usr/lib/llvm-18/include/llvm-c/Error.h \
- `sc-array-member-effects-20261010/summary.log`: "newly_admitted": "pending WK",
- `sc-array-member-effects-20261010/summary.log`: "differential_test": "not executed",
- `sc-array-member-effects-20261010/summary.log`: "whole_image_run": "WK only; none launched by SC"

The extract contains 36,805 observation/field/table rows from 109 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 493 regular files and read 135 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [sc-array-member-effects-20261010.tar.gz.001.csv](sc-array-member-effects-20261010.tar.gz.001.csv), [sc-array-member-effects-20261010.tar.gz.002.csv](sc-array-member-effects-20261010.tar.gz.002.csv), [sc-array-member-effects-20261010.tar.gz.003.csv](sc-array-member-effects-20261010.tar.gz.003.csv), [sc-array-member-effects-20261010.tar.gz.004.csv](sc-array-member-effects-20261010.tar.gz.004.csv), [sc-array-member-effects-20261010.tar.gz.005.csv](sc-array-member-effects-20261010.tar.gz.005.csv), [sc-array-member-effects-20261010.tar.gz.006.csv](sc-array-member-effects-20261010.tar.gz.006.csv).
