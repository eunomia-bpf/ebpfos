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
- `sc-private-callback-dependencies-20261009.tar.gz:artifact-counts`: member_bytes=12734429
- `sc-private-callback-dependencies-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2
- `sc-private-callback-dependencies-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=34

The extract contains 37,997 observation/field/table rows from 112 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 447 regular files and read 130 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [sc-private-callback-dependencies-20261009.tar.gz.001.csv](sc-private-callback-dependencies-20261009.tar.gz.001.csv), [sc-private-callback-dependencies-20261009.tar.gz.002.csv](sc-private-callback-dependencies-20261009.tar.gz.002.csv), [sc-private-callback-dependencies-20261009.tar.gz.003.csv](sc-private-callback-dependencies-20261009.tar.gz.003.csv), [sc-private-callback-dependencies-20261009.tar.gz.004.csv](sc-private-callback-dependencies-20261009.tar.gz.004.csv), [sc-private-callback-dependencies-20261009.tar.gz.005.csv](sc-private-callback-dependencies-20261009.tar.gz.005.csv), [sc-private-callback-dependencies-20261009.tar.gz.006.csv](sc-private-callback-dependencies-20261009.tar.gz.006.csv).
