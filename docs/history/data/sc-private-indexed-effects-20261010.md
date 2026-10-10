# sc-private-indexed-effects-20261010

Recorded 2026-10-10 from `results/sc-private-indexed-effects-20261010`. Run date 2026-10-10 (name); lane SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc private indexed effects 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-private-indexed-effects-20261010/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-private-indexed-effects-20261010/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-private-indexed-effects-20261010/static-controls/registration-base-lowered.bc -disable-output
- `sc-private-indexed-effects-20261010/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-private-indexed-effects-20261010/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-private-indexed-effects-20261010/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-private-indexed-effects-20261010/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-private-indexed-effects-20261010/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-private-indexed-effects-20261010/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-private-indexed-effects-20261010/initial-control-failure.log`: read-residences: tools/componentizer/indirect_calls/test_read_residences.cpp:49: void checkIndexedLocals(const char *): Assertion `effects.localDataStorage(local,extent)==expected && extent==32' failed.
- `sc-private-indexed-effects-20261010/static-controls/registration-base-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-private-indexed-effects-20261010/indirect-controls.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-private-indexed-effects-20261010/indirect-controls.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-private-indexed-effects-20261010/indirect-controls.log`: record_instance_wrap_controls unbounded=0 unbounded_scope=0 inbounds_unbounded=0 narrow_data=1 power_data=1 power_callback_data=0 power_callback_scope=1 wrapped_callback_data=0 wrapped_callback_scope=1
- `sc-private-indexed-effects-20261010/source-before/migrate/README.md`: match 768 cases per caller, including complete post-states and invalid requests.
- `sc-private-indexed-effects-20261010/source-before/migrate/README.md`: reverse projections,224 invalid extent/null/overlap requests and80
- `sc-private-indexed-effects-20261010/source-before/migrate/README.md`: invalid requests with unchanged target. The report independently reconstructs

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,701 regular files and read 175 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-private-indexed-effects-20261010/control.json: JSON parsing failed; preserved diagnostic lines only
- sc-private-indexed-effects-20261010/source-after/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-private-indexed-effects-20261010/source-after/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-private-indexed-effects-20261010/source-before/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-private-indexed-effects-20261010/source-before/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-private-indexed-effects-20261010.001.csv](sc-private-indexed-effects-20261010.001.csv), [sc-private-indexed-effects-20261010.002.csv](sc-private-indexed-effects-20261010.002.csv), [sc-private-indexed-effects-20261010.003.csv](sc-private-indexed-effects-20261010.003.csv), [sc-private-indexed-effects-20261010.004.csv](sc-private-indexed-effects-20261010.004.csv), [sc-private-indexed-effects-20261010.005.csv](sc-private-indexed-effects-20261010.005.csv), [sc-private-indexed-effects-20261010.006.csv](sc-private-indexed-effects-20261010.006.csv), [sc-private-indexed-effects-20261010.007.csv](sc-private-indexed-effects-20261010.007.csv), [sc-private-indexed-effects-20261010.008.csv](sc-private-indexed-effects-20261010.008.csv), [sc-private-indexed-effects-20261010.009.csv](sc-private-indexed-effects-20261010.009.csv), [sc-private-indexed-effects-20261010.010.csv](sc-private-indexed-effects-20261010.010.csv).
