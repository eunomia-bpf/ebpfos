# sc-core-field-effects-20261011

Recorded 2026-10-10 from `results/sc-core-field-effects-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc core field effects 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-core-field-effects-20261011/tool-versions.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sc-core-field-effects-20261011/controls/static-final/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-field-effects-20261011/candidate/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-field-effects-20261011/controls/static-final/registration-base-lowered.bc -disable-output
- `sc-core-field-effects-20261011/controls/static-final/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-core-field-effects-20261011/candidate/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-core-field-effects-20261011/controls/static-final/registration-registration_atomic_tp-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-core-field-effects-20261011/supported-build.log`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `sc-core-field-effects-20261011/checks.json`: indirect_initial_failure=control caller inserted after Analysis construction; source input index absent
- `sc-core-field-effects-20261011/supported-baseline.log`: pcpu_block_update: LLVM verified; printed body unchanged
- `sc-core-field-effects-20261011/supported-baseline.log`: lookup_address_in_pgd_attr: LLVM verified; printed body unchanged
- `sc-core-field-effects-20261011/supported-baseline.log`: update_cfs_rq_load_avg: LLVM verified; printed body unchanged
- `sc-core-field-effects-20261011/candidate/build.log`: In file included from /workspaces/repository/results/sc-core-field-effects-20261011/candidate/source/tools/componentizer/static_calls/pass.cpp:6:
- `sc-core-field-effects-20261011/candidate/build.log`: In file included from /workspaces/repository/results/sc-core-field-effects-20261011/candidate/source/tools/componentizer/static_calls/pass.cpp:11:
- `sc-core-field-effects-20261011/candidate/build.log`: /workspaces/repository/results/sc-core-field-effects-20261011/candidate/source/tools/componentizer/static_calls/pass.cpp:209:66: warning: missing field 'writers' initializer [-Wmissing-field-initializers]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,030 regular files and read 179 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-core-field-effects-20261011.001.csv](sc-core-field-effects-20261011.001.csv), [sc-core-field-effects-20261011.002.csv](sc-core-field-effects-20261011.002.csv), [sc-core-field-effects-20261011.003.csv](sc-core-field-effects-20261011.003.csv), [sc-core-field-effects-20261011.004.csv](sc-core-field-effects-20261011.004.csv), [sc-core-field-effects-20261011.005.csv](sc-core-field-effects-20261011.005.csv), [sc-core-field-effects-20261011.006.csv](sc-core-field-effects-20261011.006.csv), [sc-core-field-effects-20261011.007.csv](sc-core-field-effects-20261011.007.csv), [sc-core-field-effects-20261011.008.csv](sc-core-field-effects-20261011.008.csv), [sc-core-field-effects-20261011.009.csv](sc-core-field-effects-20261011.009.csv).
