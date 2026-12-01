# sc-record-domain-effects-20261011

Recorded 2026-10-10 from `results/sc-record-domain-effects-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc record domain effects 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-record-domain-effects-20261011/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-record-domain-effects-20261011/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-record-domain-effects-20261011/static-controls/registration-base-lowered.bc -disable-output
- `sc-record-domain-effects-20261011/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-record-domain-effects-20261011/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-record-domain-effects-20261011/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-record-domain-effects-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-record-domain-effects-20261011/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-record-domain-effects-20261011/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-record-domain-effects-20261011/indirect-controls-final.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-record-domain-effects-20261011/indirect-controls.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-record-domain-effects-20261011/static-controls-final.log`: Typed lowering, permitted target selection, unpermitted/open refusals: pass
- `sc-record-domain-effects-20261011/static-controls-final.log`: Read-only discovery, both select targets, prototype, callers, updates, open parameter: pass
- `sc-record-domain-effects-20261011/static-controls-final.log`: Field initializers/stores/arguments retained; distinct fields/objects separated; mutable selection refused: pass
- `sc-record-domain-effects-20261011/indirect-final/copy_open_fixture-bindings.json`: write_effects.unattributed_write_sites[0].reason=opaque_indirect_memory_effect
- `sc-record-domain-effects-20261011/indirect-final/clear-bits-callback-discovery.json`: scoped_unknown_writes[0].reason=memory_intrinsic
- `sc-record-domain-effects-20261011/indirect-final/clear-bits-callback-discovery.json`: unattributed_writes[0].reason=opaque_indirect_memory_effect

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,641 regular files and read 349 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-record-domain-effects-20261011.001.csv](sc-record-domain-effects-20261011.001.csv), [sc-record-domain-effects-20261011.002.csv](sc-record-domain-effects-20261011.002.csv), [sc-record-domain-effects-20261011.003.csv](sc-record-domain-effects-20261011.003.csv), [sc-record-domain-effects-20261011.004.csv](sc-record-domain-effects-20261011.004.csv), [sc-record-domain-effects-20261011.005.csv](sc-record-domain-effects-20261011.005.csv), [sc-record-domain-effects-20261011.006.csv](sc-record-domain-effects-20261011.006.csv), [sc-record-domain-effects-20261011.007.csv](sc-record-domain-effects-20261011.007.csv), [sc-record-domain-effects-20261011.008.csv](sc-record-domain-effects-20261011.008.csv), [sc-record-domain-effects-20261011.009.csv](sc-record-domain-effects-20261011.009.csv), [sc-record-domain-effects-20261011.010.csv](sc-record-domain-effects-20261011.010.csv), [sc-record-domain-effects-20261011.011.csv](sc-record-domain-effects-20261011.011.csv), [sc-record-domain-effects-20261011.012.csv](sc-record-domain-effects-20261011.012.csv), [sc-record-domain-effects-20261011.013.csv](sc-record-domain-effects-20261011.013.csv), [sc-record-domain-effects-20261011.014.csv](sc-record-domain-effects-20261011.014.csv), [sc-record-domain-effects-20261011.015.csv](sc-record-domain-effects-20261011.015.csv), [sc-record-domain-effects-20261011.016.csv](sc-record-domain-effects-20261011.016.csv), [sc-record-domain-effects-20261011.017.csv](sc-record-domain-effects-20261011.017.csv).
