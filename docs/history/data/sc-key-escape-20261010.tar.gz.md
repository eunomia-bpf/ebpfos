# sc-key-escape-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-key-escape-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC; stored allocation 1,859,584 bytes.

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
- `sc-key-escape-20261010/test.log`: Indexed aggregate fields retain native BTF identity; layout-only producer guesses and changed physical storage refused: pass
- `sc-key-escape-20261010/test.log`: Exact current CPU rebasing retains native fields and spans; unknown selectors, changed GS loads, non-CPU templates and code/crossing spans refused: pass
- `sc-key-escape-20261010/test.log`: Closed private scalar inputs and guarded unit induction retain bounded native effects; public, address-taken, unknown inputs, endpoint seeds, skipped endpoints and callback crossings refused: pass

The extract contains 37,469 observation/field/table rows from 128 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 545 regular files and read 155 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- sc-key-escape-20261010/baseline-keys.jsonl: oversized observation omitted
- sc-key-escape-20261010/candidate-keys.jsonl: oversized observation omitted

CSV extracts: [sc-key-escape-20261010.tar.gz.001.csv](sc-key-escape-20261010.tar.gz.001.csv), [sc-key-escape-20261010.tar.gz.002.csv](sc-key-escape-20261010.tar.gz.002.csv), [sc-key-escape-20261010.tar.gz.003.csv](sc-key-escape-20261010.tar.gz.003.csv), [sc-key-escape-20261010.tar.gz.004.csv](sc-key-escape-20261010.tar.gz.004.csv), [sc-key-escape-20261010.tar.gz.005.csv](sc-key-escape-20261010.tar.gz.005.csv).
