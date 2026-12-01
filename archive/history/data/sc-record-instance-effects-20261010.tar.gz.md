# sc-record-instance-effects-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-record-instance-effects-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 4,730,880 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc record instance effects 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-record-instance-effects-20261010/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-record-instance-effects-20261010/final.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-record-instance-effects-20261010/static-controls/lowered.bc -disable-output
- `sc-record-instance-effects-20261010/static-controls/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-record-instance-effects-20261010/final.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-record-instance-effects-20261010/static-controls/lowered.bc -disable-output
- `sc-record-instance-effects-20261010/static-controls/field-selection-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-record-instance-effects-20261010/final.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-record-instance-effects-20261010/static-controls/fields-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-record-instance-effects-20261010/checks.json`: initial_control_failure=Synthetic native types missing from layout matcher image, then mixed physical native representations incorrectly expected to match. Controls corrected; product matching remains strict. Initial output retained.
- `sc-record-instance-effects-20261010/indirect-controls-final/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-record-instance-effects-20261010/dependencies.txt`: pass.o: tools/componentizer/static_calls/pass.cpp \
- `sc-record-instance-effects-20261010/dependencies.txt`: /usr/lib/llvm-18/include/llvm/Support/Error.h \
- `sc-record-instance-effects-20261010.tar.gz:artifact-counts`: member_bytes=15916539
- `sc-record-instance-effects-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `sc-record-instance-effects-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=34

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 547 regular files and read 145 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [sc-record-instance-effects-20261010.tar.gz.001.csv](sc-record-instance-effects-20261010.tar.gz.001.csv), [sc-record-instance-effects-20261010.tar.gz.002.csv](sc-record-instance-effects-20261010.tar.gz.002.csv), [sc-record-instance-effects-20261010.tar.gz.003.csv](sc-record-instance-effects-20261010.tar.gz.003.csv), [sc-record-instance-effects-20261010.tar.gz.004.csv](sc-record-instance-effects-20261010.tar.gz.004.csv), [sc-record-instance-effects-20261010.tar.gz.005.csv](sc-record-instance-effects-20261010.tar.gz.005.csv), [sc-record-instance-effects-20261010.tar.gz.006.csv](sc-record-instance-effects-20261010.tar.gz.006.csv), [sc-record-instance-effects-20261010.tar.gz.007.csv](sc-record-instance-effects-20261010.tar.gz.007.csv).
