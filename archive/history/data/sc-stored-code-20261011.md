# sc-stored-code-20261011

Recorded 2026-10-10 from `results/sc-stored-code-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc stored code 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-stored-code-20261011/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-stored-code-20261011/candidate/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-stored-code-20261011/static-controls/registration-base-lowered.bc -disable-output
- `sc-stored-code-20261011/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-stored-code-20261011/candidate/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-stored-code-20261011/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-stored-code-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-stored-code-20261011/candidate/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-stored-code-20261011/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-stored-code-20261011/indirect-controls.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-stored-code-20261011/indirect-controls.log`: llvm-as: /workspaces/repository/results/sc-stored-code-20261011/candidate/compiler/tools/componentizer/indirect_calls/masked_store.ll: error: Could not open input file: No such file or directory
- `sc-stored-code-20261011/indirect-controls.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-stored-code-20261011/indirect-controls.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-stored-code-20261011/indirect-controls.log`: record_instance_wrap_controls unbounded=0 unbounded_scope=0 inbounds_unbounded=0 narrow_data=1 power_data=1 power_callback_data=0 power_callback_scope=1 wrapped_callback_data=0 wrapped_callback_scope=1
- `sc-stored-code-20261011/candidate/sources.json`: tools/componentizer/plan/x86_ir_pass.cpp=91e7de56c94da7595ed448c02188dfa68dddb5400192298e61bb2d755d8c412d
- `sc-stored-code-20261011/candidate/sources.json`: tools/componentizer/sections/pass.cpp=8568c6a29887add3cefe8b8897c4be32bcd8f6a334d7e0f52a01c5442b18c8a3
- `sc-stored-code-20261011/candidate/sources.json`: tools/componentizer/static_calls/pass.cpp=39c7c8615a16baeda3f82f36fbaca064c660dcfc389a0285742aa9dbbd0b4947

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,910 regular files and read 176 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-stored-code-20261011.001.csv](sc-stored-code-20261011.001.csv), [sc-stored-code-20261011.002.csv](sc-stored-code-20261011.002.csv), [sc-stored-code-20261011.003.csv](sc-stored-code-20261011.003.csv), [sc-stored-code-20261011.004.csv](sc-stored-code-20261011.004.csv), [sc-stored-code-20261011.005.csv](sc-stored-code-20261011.005.csv), [sc-stored-code-20261011.006.csv](sc-stored-code-20261011.006.csv), [sc-stored-code-20261011.007.csv](sc-stored-code-20261011.007.csv), [sc-stored-code-20261011.008.csv](sc-stored-code-20261011.008.csv), [sc-stored-code-20261011.009.csv](sc-stored-code-20261011.009.csv).
