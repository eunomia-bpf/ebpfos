# sc-core-field-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-field-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/FROZEN-CALL-VALUES-20261011.md](../../archive/experiments/sc-static-calls/FROZEN-CALL-VALUES-20261011.md):

> Key CSV. Raw frozen sources, failed baseline,
> scoped queries, checks and logs: `results/sc-core-field-effects-20261011/`,
> compressed after publication to `results/sc-core-field-effects-20261011.tar.gz`.
> LLVM/Clang 18.1.3; baseline compiler `906fb58ef`, libbpf headers `3fde97bea`;
> canonical IR/BTF read in place. The retained first diagnostic link fails for
> missing `-lbpf`; the existing shared `-l:libbpf.so.1` recipe builds successfully.
> No whole-image run or new closure fixture was launched.

Recorded command/input/tool observations:

- `sc-core-field-effects-20261011/tool-versions.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sc-core-field-effects-20261011/commands.txt`: Canonical files are referenced in place, never copied.
- `sc-core-field-effects-20261011/commands.txt`: Frozen source compiler: 906fb58efc74897e73cc56717430c516b6a74e79; headers: 3fde97bea1f6caa057d169fe10f92594981e3775.

Observed results (source statements, including failed attempts):

- `sc-core-field-effects-20261011/supported-build.log`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `sc-core-field-effects-20261011/commands.txt`: Supported baseline and candidate query compiled using the same -O0 flags. The first supported query link used -lbpf and failed; the retained corrected command uses -l:libbpf.so.1.
- `sc-core-field-effects-20261011/supported-baseline.log`: pcpu_block_update: LLVM verified; printed body unchanged
- `sc-core-field-effects-20261011/supported-baseline.log`: lookup_address_in_pgd_attr: LLVM verified; printed body unchanged
- `sc-core-field-effects-20261011/supported-baseline.log`: update_cfs_rq_load_avg: LLVM verified; printed body unchanged
- `sc-core-field-effects-20261011/saved-writers.json`: [38].reason=unmapped_code_residence
- `sc-core-field-effects-20261011/saved-writers.json`: [39].reason=unmapped_code_residence
- `sc-core-field-effects-20261011/saved-writers.json`: [40].reason=unmapped_code_residence

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,036 regular files and read 183 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-core-field-effects-20261011.tar.gz.001.csv](sc-core-field-effects-20261011.tar.gz.001.csv), [sc-core-field-effects-20261011.tar.gz.002.csv](sc-core-field-effects-20261011.tar.gz.002.csv), [sc-core-field-effects-20261011.tar.gz.003.csv](sc-core-field-effects-20261011.tar.gz.003.csv), [sc-core-field-effects-20261011.tar.gz.004.csv](sc-core-field-effects-20261011.tar.gz.004.csv), [sc-core-field-effects-20261011.tar.gz.005.csv](sc-core-field-effects-20261011.tar.gz.005.csv), [sc-core-field-effects-20261011.tar.gz.006.csv](sc-core-field-effects-20261011.tar.gz.006.csv), [sc-core-field-effects-20261011.tar.gz.007.csv](sc-core-field-effects-20261011.tar.gz.007.csv), [sc-core-field-effects-20261011.tar.gz.008.csv](sc-core-field-effects-20261011.tar.gz.008.csv), [sc-core-field-effects-20261011.tar.gz.009.csv](sc-core-field-effects-20261011.tar.gz.009.csv).
