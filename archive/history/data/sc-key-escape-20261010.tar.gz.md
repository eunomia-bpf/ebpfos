# sc-key-escape-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-key-escape-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 1,859,584 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-sc-static-calls-rounds.md](../../../docs/history/2026-10-10-sc-static-calls-rounds.md):

> The updater's two local pointer-slot stores no longer contribute global
> callback effects: their merged addresses have only bounded, noncapturing
> readers. All other **65 hub/update rows** and **804 core rows** are unchanged.
> Remaining unknown updates/writes keep both leading bindings open; no immediate
> closure gain is predicted. Compiler controls cover foreign domains, writes,
> capture, overruns, callback views and advancing cycles. Acceptance awaits WK.
> Raw: `results/sc-key-escape-20261010.tar.gz` (`key-delta.json`, `stores-delta.json`,
> `summary.json`, compiler-control logs). The externally visible APIC key remains
> subject to unknown writers; its IR users alone do not prove exclusivity
> (`uses.json`). No KVM differential or admission credit.

Recorded command/input/tool observations:

- `sc-key-escape-20261010/static_calls-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-key-escape-20261010/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-key-escape-20261010/static_calls-controls/lowered.bc -disable-output
- `sc-key-escape-20261010/static_calls-controls/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-key-escape-20261010/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-key-escape-20261010/static_calls-controls/lowered.bc -disable-output
- `sc-key-escape-20261010/static_calls-controls/field-selection-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-key-escape-20261010/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-key-escape-20261010/static_calls-controls/fields-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-key-escape-20261010/indirect_calls-controls/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-key-escape-20261010/static_calls-controls/__SCK__open-rejection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-key-escape-20261010/files.json`: baseline/tools/componentizer/static_calls/pass.cpp=fee4885b93f6feaa0b6609dd4b0fc058b075d03996287937117ec70b69c1ae78
- `sc-key-escape-20261010/files.json`: candidate/tools/componentizer/static_calls/pass.cpp=fee4885b93f6feaa0b6609dd4b0fc058b075d03996287937117ec70b69c1ae78
- `sc-key-escape-20261010/indirect_calls-controls/argument_escape_fixture-bindings.json`: write_effects.unattributed_by_reason.opaque_indirect_memory_effect=4
- `sc-key-escape-20261010.tar.gz:artifact-counts`: regular_files=545
- `sc-key-escape-20261010.tar.gz:artifact-counts`: member_bytes=9833093
- `sc-key-escape-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=34

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 545 regular files and read 156 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-key-escape-20261010/baseline-keys.jsonl: oversized observation omitted
- sc-key-escape-20261010/candidate-keys.jsonl: oversized observation omitted

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [sc-key-escape-20261010.tar.gz.001.csv](sc-key-escape-20261010.tar.gz.001.csv), [sc-key-escape-20261010.tar.gz.002.csv](sc-key-escape-20261010.tar.gz.002.csv), [sc-key-escape-20261010.tar.gz.003.csv](sc-key-escape-20261010.tar.gz.003.csv), [sc-key-escape-20261010.tar.gz.004.csv](sc-key-escape-20261010.tar.gz.004.csv), [sc-key-escape-20261010.tar.gz.005.csv](sc-key-escape-20261010.tar.gz.005.csv).
