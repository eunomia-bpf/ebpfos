# sc-core-null-inputs-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-null-inputs-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/SELECTED-CONTAINERS-20261011.md](../../archive/experiments/sc-static-calls/SELECTED-CONTAINERS-20261011.md):

> Key CSV. Raw frozen C++ sources, paired
> queries, identities and compiler controls: `results/sc-core-null-inputs-20261011/`,
> compressed after publication to `results/sc-core-null-inputs-20261011.tar.gz`.
> The first candidate resolves zero spans; a misplaced edit fails to build.
> The first boundary control misconstructs its BTF records; another assertion
> mistakes an existing scalar field identity for a callback identity. Corrected
> controls pass. The BTF append lesson
> retains a direct API reproduction. Canonical IR/BTF and WK inputs are read
> in place; no image batch or execution fixture was launched.

Recorded command/input/tool observations:

- `sc-core-null-inputs-20261011/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-null-inputs-20261011/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-null-inputs-20261011/static-controls/registration-base-lowered.bc -disable-output
- `sc-core-null-inputs-20261011/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-null-inputs-20261011/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-null-inputs-20261011/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-core-null-inputs-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-null-inputs-20261011/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-null-inputs-20261011/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-core-null-inputs-20261011/indirect-controls.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-core-null-inputs-20261011/static-controls/registration-base-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-core-null-inputs-20261011/object-checked.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-core-null-inputs-20261011/object-checked.log`: record_instance_wrap_controls unbounded=0 unbounded_scope=0 inbounds_unbounded=0 narrow_data=1 power_data=1 power_callback_data=0 power_callback_scope=1 wrapped_callback_data=0 wrapped_callback_scope=1
- `sc-core-null-inputs-20261011/object-checked.log`: identity_phi_container_effects_and_refusals=pass
- `sc-core-null-inputs-20261011/source-baseline/tools/componentizer/migrate/README.md`: match 768 cases per caller, including complete post-states and invalid requests.
- `sc-core-null-inputs-20261011/source-baseline/tools/componentizer/migrate/README.md`: reverse projections,224 invalid extent/null/overlap requests and80
- `sc-core-null-inputs-20261011/source-baseline/tools/componentizer/migrate/README.md`: invalid requests with unchanged target. The report independently reconstructs

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,007 regular files and read 216 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-core-null-inputs-20261011/btf-append.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-core-null-inputs-20261011/source-baseline/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-core-null-inputs-20261011/source-baseline/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-core-null-inputs-20261011.tar.gz.001.csv](sc-core-null-inputs-20261011.tar.gz.001.csv), [sc-core-null-inputs-20261011.tar.gz.002.csv](sc-core-null-inputs-20261011.tar.gz.002.csv), [sc-core-null-inputs-20261011.tar.gz.003.csv](sc-core-null-inputs-20261011.tar.gz.003.csv), [sc-core-null-inputs-20261011.tar.gz.004.csv](sc-core-null-inputs-20261011.tar.gz.004.csv), [sc-core-null-inputs-20261011.tar.gz.005.csv](sc-core-null-inputs-20261011.tar.gz.005.csv), [sc-core-null-inputs-20261011.tar.gz.006.csv](sc-core-null-inputs-20261011.tar.gz.006.csv), [sc-core-null-inputs-20261011.tar.gz.007.csv](sc-core-null-inputs-20261011.tar.gz.007.csv), [sc-core-null-inputs-20261011.tar.gz.008.csv](sc-core-null-inputs-20261011.tar.gz.008.csv), [sc-core-null-inputs-20261011.tar.gz.009.csv](sc-core-null-inputs-20261011.tar.gz.009.csv), [sc-core-null-inputs-20261011.tar.gz.010.csv](sc-core-null-inputs-20261011.tar.gz.010.csv), [sc-core-null-inputs-20261011.tar.gz.011.csv](sc-core-null-inputs-20261011.tar.gz.011.csv), [sc-core-null-inputs-20261011.tar.gz.012.csv](sc-core-null-inputs-20261011.tar.gz.012.csv).
