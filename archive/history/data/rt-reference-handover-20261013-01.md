# rt-reference-handover-20261013-01

Recorded 2026-10-10 from `results/rt-reference-handover-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt reference handover 20261013 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-reference-handover-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !633, globals: !4363, splitDebugInlining: false, nameTableKind: None)
- `rt-reference-handover-20261013-01/entry2-ir.log.gz`: !4386 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-reference-handover-20261013-01/runtime-owner-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !842, globals: !2095, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-reference-handover-20261013-01/entry2-ir.log.gz`: !77 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-reference-handover-20261013-01/entry2-ir.log.gz`: !78 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-reference-handover-20261013-01/manager2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-reference-handover-20261013-01/work/manager2-idioms.bc", "-o", "/workspaces/repository/results/rt-reference-handover-20261013-01/work/manager2-assembly.bc"], "rc": 0}
- `rt-reference-handover-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-reference-handover-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-reference-handover-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-reference-handover-20261013-01/runtime-owner-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handove
- `rt-reference-handover-20261013-01/entry2-preprocess.log.gz`: ({ const typeof(*(bitmap)) mask__ = (mask), bits__ = (bits); typeof(*(bitmap)) old__, new__; old__ = ({ do { __attribute__((__noreturn__)) extern void __compiletime_assert_116(void) __attribute__((__error__("Unsupported access size for {READ,WRITE}_ONCE()."))); if (!((sizeof(*(bitmap)) == sizeof(char) || sizeof(*(bitmap)) == sizeof(short) || sizeof(*(bitmap)) == sizeof(int) || sizeof(*(bitmap)) == sizeof(long)) || sizeof(*(bitmap)) == sizeof(long long))) __compiletime_assert_116(); } while (0); (*(const volatile typeof( _Generic((*(bitmap)), char: (char)0, unsigned char: (unsigned char)0, signed char: (signed char)0, unsigned short:
- `rt-reference-handover-20261013-01/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-reference-handover-20261013-01/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-reference-handover-20261013-01/work/entry1-prepared.bc"], "rc": 0}
- `rt-reference-handover-20261013-01/manager2-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-reference-handover-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-refe

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 307 regular files and read 109 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-reference-handover-20261013-01.001.csv](rt-reference-handover-20261013-01.001.csv).
