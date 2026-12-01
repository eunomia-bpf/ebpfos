# sc-translation-effects-20261011

Recorded 2026-10-10 from `results/sc-translation-effects-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc translation effects 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-translation-effects-20261011/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-translation-effects-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-translation-effects-20261011/static-controls/registration-base-lowered.bc -disable-output
- `sc-translation-effects-20261011/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-translation-effects-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-translation-effects-20261011/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-translation-effects-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-translation-effects-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-translation-effects-20261011/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-translation-effects-20261011/indirect-controls.log`: asm-memory-effects: /workspaces/repository/results/sc-translation-effects-20261011/candidate/tools/componentizer/indirect_calls/test_asm_memory_effects.cpp:70: int main(): Assertion `invalidationDescriptor && invalidationDescriptor->reads && !invalidationDescriptor->writes && invalidationDescriptor->unknownReads && !invalidationDescriptor->unknownWrites && invalidationDescriptor->accesses.size()==1 && invalidationDescriptor->accesses[0].bytes==16 && invalidationDescriptor->accesses[0].offset==8 && !invalidationDescriptor->pointerRead' failed.
- `sc-translation-effects-20261011/indirect-controls.log`: subprocess.CalledProcessError: Command '['/workspaces/repository/results/sc-translation-effects-20261011/indirect-controls/asm-memory-effects']' died with <Signals.SIGABRT: 6>.
- `sc-translation-effects-20261011/static-controls-final.log`: Typed lowering, permitted target selection, unpermitted/open refusals: pass
- `sc-translation-effects-20261011/static-controls-final.log`: Read-only discovery, both select targets, prototype, callers, updates, open parameter: pass
- `sc-translation-effects-20261011/static-controls-final.log`: Field initializers/stores/arguments retained; distinct fields/objects separated; mutable selection refused: pass
- `sc-translation-effects-20261011/candidate/tools/componentizer/migrate/README.md`: match 768 cases per caller, including complete post-states and invalid requests.
- `sc-translation-effects-20261011/candidate/tools/componentizer/migrate/README.md`: reverse projections,224 invalid extent/null/overlap requests and80
- `sc-translation-effects-20261011/candidate/tools/componentizer/migrate/README.md`: invalid requests with unchanged target. The report independently reconstructs

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,942 regular files and read 236 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-translation-effects-20261011/baseline/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-translation-effects-20261011/baseline/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-translation-effects-20261011/candidate/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-translation-effects-20261011/candidate/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-translation-effects-20261011.001.csv](sc-translation-effects-20261011.001.csv), [sc-translation-effects-20261011.002.csv](sc-translation-effects-20261011.002.csv), [sc-translation-effects-20261011.003.csv](sc-translation-effects-20261011.003.csv), [sc-translation-effects-20261011.004.csv](sc-translation-effects-20261011.004.csv), [sc-translation-effects-20261011.005.csv](sc-translation-effects-20261011.005.csv), [sc-translation-effects-20261011.006.csv](sc-translation-effects-20261011.006.csv), [sc-translation-effects-20261011.007.csv](sc-translation-effects-20261011.007.csv), [sc-translation-effects-20261011.008.csv](sc-translation-effects-20261011.008.csv), [sc-translation-effects-20261011.009.csv](sc-translation-effects-20261011.009.csv), [sc-translation-effects-20261011.010.csv](sc-translation-effects-20261011.010.csv), [sc-translation-effects-20261011.011.csv](sc-translation-effects-20261011.011.csv), [sc-translation-effects-20261011.012.csv](sc-translation-effects-20261011.012.csv), [sc-translation-effects-20261011.013.csv](sc-translation-effects-20261011.013.csv), [sc-translation-effects-20261011.014.csv](sc-translation-effects-20261011.014.csv).
