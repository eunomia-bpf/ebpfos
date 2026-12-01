# sc-effect-lookup-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-effect-lookup-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/EFFECT-LOOKUP-20261011.md](../../archive/experiments/sc-static-calls/EFFECT-LOOKUP-20261011.md):

> Key CSV. Raw `results/sc-effect-lookup-20261011/`,
> retained as `results/sc-effect-lookup-20261011.tar.gz`: frozen sources, failed
> and repaired bitcode controls, scoped queries, saved WK rows and compiler logs.
> Canonical IR/BTF/images are read in place; no full-image run or KVM execution.

Recorded command/input/tool observations:

- `results/sc-effect-lookup-20261011/static_calls-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-effect-lookup-20261011/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-effect-lookup-20261011/static_calls-controls/lowered.bc -disable-output
- `results/sc-effect-lookup-20261011/static_calls-controls/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-effect-lookup-20261011/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-effect-lookup-20261011/static_calls-controls/lowered.bc -disable-output
- `results/sc-effect-lookup-20261011/static_calls-controls/field-selection-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-effect-lookup-20261011/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-effect-lookup-20261011/static_calls-controls/fields-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `results/sc-effect-lookup-20261011/indirect_calls-controls/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `results/sc-effect-lookup-20261011/indirect_calls-tests.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `results/sc-effect-lookup-20261011/check-run.log`: Plugin and both compiler suites pass
- `results/sc-effect-lookup-20261011/commit.json`: path_count=7
- `results/sc-effect-lookup-20261011/indirect_calls-controls/argument_escape_fixture-bindings.json`: write_effects.unattributed_by_reason.opaque_indirect_memory_effect=5
- `results/sc-effect-lookup-20261011/wk-status.txt`: | linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 66 | V |
- `results/sc-effect-lookup-20261011/wk-status.txt`: | inline assembly: locked opcode=OR8mi; atomic memory update requires typed storage or instruction-result binding | 61 | U |
- `results/sc-effect-lookup-20261011/wk-status.txt`: U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T002309Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,728 regular files and read 197 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-effect-lookup-20261011.tar.gz.001.csv](sc-effect-lookup-20261011.tar.gz.001.csv), [sc-effect-lookup-20261011.tar.gz.002.csv](sc-effect-lookup-20261011.tar.gz.002.csv), [sc-effect-lookup-20261011.tar.gz.003.csv](sc-effect-lookup-20261011.tar.gz.003.csv), [sc-effect-lookup-20261011.tar.gz.004.csv](sc-effect-lookup-20261011.tar.gz.004.csv), [sc-effect-lookup-20261011.tar.gz.005.csv](sc-effect-lookup-20261011.tar.gz.005.csv), [sc-effect-lookup-20261011.tar.gz.006.csv](sc-effect-lookup-20261011.tar.gz.006.csv), [sc-effect-lookup-20261011.tar.gz.007.csv](sc-effect-lookup-20261011.tar.gz.007.csv), [sc-effect-lookup-20261011.tar.gz.008.csv](sc-effect-lookup-20261011.tar.gz.008.csv), [sc-effect-lookup-20261011.tar.gz.009.csv](sc-effect-lookup-20261011.tar.gz.009.csv), [sc-effect-lookup-20261011.tar.gz.010.csv](sc-effect-lookup-20261011.tar.gz.010.csv).
