# sc-core-cpu-select-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-cpu-select-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CALLER-STORAGE-EFFECTS-20261011.md](../../archive/experiments/sc-static-calls/CALLER-STORAGE-EFFECTS-20261011.md):

> Key CSV: 167 data rows. Raw frozen
> sources, scoped queries, outputs, unchanged-body checks and compiler controls:
> `results/sc-core-cpu-select-effects-20261011/`, compressed after publication
> to `results/sc-core-cpu-select-effects-20261011.tar.gz`. Baseline `5d33eb703`,
> libbpf headers `3fde97bea`; LLVM 18.1.3. Canonical IR/BTF under
> `/workspaces/canonical/20261006-2d3e88d9f/` and WK's prepared IR were read in
> place. Other source effects remain unread in these scoped queries, so they
> cannot publish complete image bindings.

Recorded command/input/tool observations:

- `sc-core-cpu-select-effects-20261011/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-cpu-select-effects-20261011/candidate/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-cpu-select-effects-20261011/static-controls/registration-base-lowered.bc -disable-output
- `sc-core-cpu-select-effects-20261011/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-cpu-select-effects-20261011/candidate/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-cpu-select-effects-20261011/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-core-cpu-select-effects-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-cpu-select-effects-20261011/candidate/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-cpu-select-effects-20261011/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-core-cpu-select-effects-20261011/indirect-controls.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-core-cpu-select-effects-20261011/static-controls/registration-base-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-core-cpu-select-effects-20261011/indirect-controls.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-core-cpu-select-effects-20261011/indirect-controls.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-core-cpu-select-effects-20261011/indirect-controls.log`: record_instance_wrap_controls unbounded=0 unbounded_scope=0 inbounds_unbounded=0 narrow_data=1 power_data=1 power_callback_data=0 power_callback_scope=1 wrapped_callback_data=0 wrapped_callback_scope=1
- `sc-core-cpu-select-effects-20261011/baseline-new-control.log`: Selected source containers cover only the selected span; incoming overlays, smaller parents, NULL/unknown, erased code, extent and dominance refusals retained: pass
- `sc-core-cpu-select-effects-20261011/baseline-new-control.log`: Erased PHI source containers constrain only effects; missing/late anchors, overlays, overruns, unknown inputs and erased code refuse: pass
- `sc-core-cpu-select-effects-20261011/baseline-new-control.log`: Wrapped data-only records retain all native views, complete access widths, erased code and field identity refusals: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,440 regular files and read 195 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-core-cpu-select-effects-20261011.tar.gz.001.csv](sc-core-cpu-select-effects-20261011.tar.gz.001.csv), [sc-core-cpu-select-effects-20261011.tar.gz.002.csv](sc-core-cpu-select-effects-20261011.tar.gz.002.csv), [sc-core-cpu-select-effects-20261011.tar.gz.003.csv](sc-core-cpu-select-effects-20261011.tar.gz.003.csv), [sc-core-cpu-select-effects-20261011.tar.gz.004.csv](sc-core-cpu-select-effects-20261011.tar.gz.004.csv), [sc-core-cpu-select-effects-20261011.tar.gz.005.csv](sc-core-cpu-select-effects-20261011.tar.gz.005.csv), [sc-core-cpu-select-effects-20261011.tar.gz.006.csv](sc-core-cpu-select-effects-20261011.tar.gz.006.csv), [sc-core-cpu-select-effects-20261011.tar.gz.007.csv](sc-core-cpu-select-effects-20261011.tar.gz.007.csv), [sc-core-cpu-select-effects-20261011.tar.gz.008.csv](sc-core-cpu-select-effects-20261011.tar.gz.008.csv), [sc-core-cpu-select-effects-20261011.tar.gz.009.csv](sc-core-cpu-select-effects-20261011.tar.gz.009.csv), [sc-core-cpu-select-effects-20261011.tar.gz.010.csv](sc-core-cpu-select-effects-20261011.tar.gz.010.csv).
