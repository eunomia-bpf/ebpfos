# sc-integer-address-erasure-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-integer-address-erasure-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 4,358,144 bytes.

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

- `sc-integer-address-erasure-20261010/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-integer-address-erasure-20261010/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-integer-address-erasure-20261010/static-controls/lowered.bc -disable-output
- `sc-integer-address-erasure-20261010/static-controls/field-selection-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-integer-address-erasure-20261010/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-integer-address-erasure-20261010/static-controls/fields-lowered.bc -disable-output
- `sc-integer-address-erasure-20261010/static-controls/key_store_control-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-integer-address-erasure-20261010/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-integer-address-erasure-20261010/static-controls/key_store_control-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-integer-address-erasure-20261010/static-controls/__SCK__open-rejection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-integer-address-erasure-20261010/static-controls/field-selection-rejection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-integer-address-erasure-20261010/reported/archive/experiments/sc-static-calls/STATUS.md`: | Rule | Functions newly admitted | Differential test |
- `sc-integer-address-erasure-20261010/reported/archive/experiments/sc-static-calls/STATUS.md`: Existing static/indirect compiler controls pass.
- `sc-integer-address-erasure-20261010/reported/archive/experiments/sc-static-calls/STATUS.md`: Target verdict replay: `results/sc-hub-verdicts-20261010.tar.gz`
- `sc-integer-address-erasure-20261010.tar.gz:artifact-counts`: member_bytes=15133561
- `sc-integer-address-erasure-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=33
- `sc-integer-address-erasure-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 494 regular files and read 136 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [sc-integer-address-erasure-20261010.tar.gz.001.csv](sc-integer-address-erasure-20261010.tar.gz.001.csv), [sc-integer-address-erasure-20261010.tar.gz.002.csv](sc-integer-address-erasure-20261010.tar.gz.002.csv), [sc-integer-address-erasure-20261010.tar.gz.003.csv](sc-integer-address-erasure-20261010.tar.gz.003.csv), [sc-integer-address-erasure-20261010.tar.gz.004.csv](sc-integer-address-erasure-20261010.tar.gz.004.csv), [sc-integer-address-erasure-20261010.tar.gz.005.csv](sc-integer-address-erasure-20261010.tar.gz.005.csv), [sc-integer-address-erasure-20261010.tar.gz.006.csv](sc-integer-address-erasure-20261010.tar.gz.006.csv).
