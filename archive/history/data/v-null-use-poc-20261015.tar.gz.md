# v-null-use-poc-20261015.tar.gz

Recorded 2026-10-10 from `results/v-null-use-poc-20261015.tar.gz`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/CHECKED-NULL-USES-20261015.md](../../../experiments/v-verifier/CHECKED-NULL-USES-20261015.md):

> Raw: `results/v-null-use-poc-20261015/` (`summary.json.gz`, paired records,
> `class-restoration.json.gz`, `class-missing.json.gz`, frozen checks archive).
> The representative attempt reuses the admitted `generic_fillattr` object and
> an actual mapped-file inode. A separate native boot completes128 metadata
> cases. The compiled object loads, but L1 prohibits BPF_PROG_TEST_RUN when
> `kop_terminal_effect` is set; no compiled execution/differential is credited.
> Initial annotation/build, sysfs and stock bpf_throw/unwinder failures remain raw.

Recorded command/input/tool observations:

- `v-null-use-poc-20261015/negative-binding.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/v-null-use-poc-20261015/frozen-null-checks.so -passes=ebpfos-checked-null-uses,verify /workspaces/repository/.build/v-null-use-poc-20261015/negative-binding/missing.ll -o /workspaces/repository/.build/v-null-use-poc-20261015/negative-binding/output.bc

Observed results (source statements, including failed attempts):

- `v-null-use-poc-20261015/publication-and-retirement.json.gz`: paths.docs/lessons/earlier-stops-mask-later-failure-counts.md=18d56aebd1d907a7588c39bb76931bb3b71b33cf
- `v-null-use-poc-20261015/verdicts.json.gz`: [0].subprogram_verdicts[0].verdict=rejected
- `v-null-use-poc-20261015/class-missing.json.gz`: [0].reason=WK retired actual codegen input and scoped source prefix; exact original image preparation unavailable
- `v-null-use-poc-20261015/class-missing.json.gz`: [1].reason=WK retired actual codegen input and scoped source prefix; exact original image preparation unavailable
- `v-null-use-poc-20261015/class-missing.json.gz`: [2].reason=WK retired actual codegen input and scoped source prefix; exact original image preparation unavailable
- `v-null-use-poc-20261015/class-restoration.json.gz`: missing[34].subprogram_verdicts[0].subprogram=1
- `v-null-use-poc-20261015/class-restoration.json.gz`: missing[34].subprogram_verdicts[0].verdict=rejected
- `v-null-use-poc-20261015/class-restoration.json.gz`: missing[34].verdict_cache_key=1c00a5c4f12b3490ab06a46defc9ae57735457cd3f90b2ff4ef22f50875d8438

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 315 regular files and read 52 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-null-use-poc-20261015.tar.gz.001.csv](v-null-use-poc-20261015.tar.gz.001.csv), [v-null-use-poc-20261015.tar.gz.002.csv](v-null-use-poc-20261015.tar.gz.002.csv), [v-null-use-poc-20261015.tar.gz.003.csv](v-null-use-poc-20261015.tar.gz.003.csv), [v-null-use-poc-20261015.tar.gz.004.csv](v-null-use-poc-20261015.tar.gz.004.csv), [v-null-use-poc-20261015.tar.gz.005.csv](v-null-use-poc-20261015.tar.gz.005.csv).
