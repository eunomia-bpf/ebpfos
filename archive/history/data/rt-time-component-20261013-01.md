# rt-time-component-20261013-01

Recorded 2026-10-10 from `results/rt-time-component-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/README.md](../../archive/experiments/rt-component-runtime/README.md):

> ```sh
> python3 archive/experiments/rt-component-runtime/run_time.py --out results/rt-time-component-20261013-04
> python3 archive/experiments/rt-component-runtime/extract_time.py \
>   --run results/rt-time-component-20261013-04 \
>   --first results/rt-time-component-20261013-03 \
>   --regression results/rt-time-component-accounting-regression-20261013-01 \
>   --attempts results/rt-time-component-20261013-01 results/rt-time-component-20261013-02
> ```

Recorded command/input/tool observations:

- `rt-time-component-20261013-01/manager-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !843, globals: !2097, splitDebugInlining: false, nameTableKind: None)
- `rt-time-component-20261013-01/manager-ir.log.gz`: !2101 = distinct !DICompileUnit(language: DW_LANG_C11, file: !2102, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2103, retainedTypes: !2104, globals: !3225, splitDebugInlining: false, nameTableKind: None)
- `rt-time-component-20261013-01/manager-ir.log.gz`: !3237 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3238, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3239, retainedTypes: !3245, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-time-component-20261013-01/linux-native.log.gz`: /workspaces/repository/kernel/include/linux/fs.h:2435:15: error: static assertion failed due to requirement 'sizeof(struct filename) % 64 == 0': sizeof(struct filename) % 64 == 0
- `rt-time-component-20261013-01/linux-native.log.gz`: /workspaces/repository/kernel/include/linux/ns_common.h:25:23: error: no member named 'ns_id' in 'struct ns_common'
- `rt-time-component-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-
- `rt-time-component-20261013-01/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-time-component-20261013-01/manager-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-component-20261013-01/work
- `rt-time-component-20261013-01/failure.log.gz`: /workspaces/repository/kernel/include/linux/ns_common.h:62:26: error: no member named '__ns_ref_active' in 'struct ns_common'
- `rt-time-component-20261013-01/failure.log.gz`: /workspaces/repository/kernel/arch/x86/include/asm/ftrace.h:9:3: error: Compiler does not support fentry?
- `rt-time-component-20261013-01/failure.log.gz`: 9 | # error Compiler does not support fentry?

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 60 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-time-component-20261013-01.001.csv](rt-time-component-20261013-01.001.csv).
