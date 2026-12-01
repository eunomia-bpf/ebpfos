# rt-storage-unpinned-20261013-01.tar.gz

Recorded 2026-10-10 from `results/rt-storage-unpinned-20261013-01.tar.gz`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/owned-storage-analysis.md](../../archive/experiments/rt-component-runtime/owned-storage-analysis.md):

> Host attempt 01 stops before
> any guest because the no-reference controller leaves its acquisition diagnostic
> helper unused under `-Werror`. Marking that helper unused in this mode repairs the
> build. Product source and runtime checks are unchanged by the correction.
> The real no-reference control is run 02, distinct from that host failure.

Recorded command/input/tool observations:

- `rt-storage-unpinned-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !633, globals: !4363, splitDebugInlining: false, nameTableKind: None)
- `rt-storage-unpinned-20261013-01/entry2-ir.log.gz`: !4386 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-storage-unpinned-20261013-01/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !633, globals: !4363, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-storage-unpinned-20261013-01/entry2-ir.log.gz`: !77 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-storage-unpinned-20261013-01/entry2-ir.log.gz`: !78 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-storage-unpinned-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-storage-unpinned-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinn
- `rt-storage-unpinned-20261013-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinn
- `rt-storage-unpinned-20261013-01/entry2-preprocess.log.gz`: do { do { __attribute__((__noreturn__)) extern void __compiletime_assert_115(void) __attribute__((__error__("Unsupported access size for {READ,WRITE}_ONCE()."))); if (!((sizeof(*bitmap) == sizeof(char) || sizeof(*bitmap) == sizeof(short) || sizeof(*bitmap) == sizeof(int) || sizeof(*bitmap) == sizeof(long)) || sizeof(*bitmap) == sizeof(long long))) __compiletime_assert_115(); } while (0); do { *(volatile typeof(*bitmap) *)&(*bitmap) = (value); } while (0); } while (0);
- `rt-storage-unpinned-20261013-01/entry2-preprocess.log.gz`: ({ const typeof(*(bitmap)) mask__ = (mask), bits__ = (bits); typeof(*(bitmap)) old__, new__; old__ = ({ do { __attribute__((__noreturn__)) extern void __compiletime_assert_116(void) __attribute__((__error__("Unsupported access size for {READ,WRITE}_ONCE()."))); if (!((sizeof(*(bitmap)) == sizeof(char) || sizeof(*(bitmap)) == sizeof(short) || sizeof(*(bitmap)) == sizeof(int) || sizeof(*(bitmap)) == sizeof(long)) || sizeof(*(bitmap)) == sizeof(long long))) __compiletime_assert_116(); } while (0); (*(const volatile typeof( _Generic((*(bitmap)), char: (char)0, unsigned char: (unsigned char)0, signed char: (signed char)0, unsigned short:
- `rt-storage-unpinned-20261013-01/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-storage-unpinned-20261013-01/work/entry1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 116 regular files and read 68 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-storage-unpinned-20261013-01.tar.gz.001.csv](rt-storage-unpinned-20261013-01.tar.gz.001.csv).
