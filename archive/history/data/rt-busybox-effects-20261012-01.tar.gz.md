# rt-busybox-effects-20261012-01.tar.gz

Recorded 2026-10-10 from `results/rt-busybox-effects-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/vm-effects-analysis.md](../../archive/experiments/rt-component-runtime/vm-effects-analysis.md):

> Raw evidence is `results/rt-busybox-effects-20261012-01/` and `-02/`; `02`
> is the passing run. Compressed inputs, compiler records, preprocessed kernel
> declarations, IR, ELF objects, commands, serial output, verifier logs and guest
> tables are retained. The unchanged in-place L1 image is
> `.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
> `1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
> Both guests use KVM, four CPUs, 1 GiB, Linux 7.1.8 and LLVM 18.1.3. The
> captured seven-stage compiler pipeline builds the C runtime, including
> `effects.c` and `execution_effects.c`, into the admitted graph. The C++
> controller uses libbpf to load and drive it; native runtime/source objects
> execute only in the separate oracle guest. No kernel, KOperation, native-set
> registration or verifier rule changes, and no whole-image batch runs.

Recorded command/input/tool observations:

- `rt-busybox-effects-20261012-01/v2-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1033, globals: !7544, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-effects-20261012-01/v2-ir.log.gz`: !7547 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7548, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !7549, retainedTypes: !7994, globals: !15533, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-effects-20261012-01/v2-ir.log.gz`: !15538 = distinct !DICompileUnit(language: DW_LANG_C11, file: !15539, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !15540, retainedTypes: !23426, globals: !23861, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-busybox-effects-20261012-01/segment-v1-native-preprocess.log.gz`: extern void __stack_chk_fail(void);
- `rt-busybox-effects-20261012-01/segment-v1-native-preprocess.log.gz`: ___GFP_RETRY_MAYFAIL_BIT,
- `rt-busybox-effects-20261012-01/storage-native.log.gz`: /workspaces/repository/.build/u-cpu-image-172/source/arch/x86/include/asm/alternative.h:145:74: warning: expression result unused [-Wunused-value]
- `rt-busybox-effects-20261012-01/storage-native.log.gz`: /workspaces/repository/.build/u-cpu-image-172/source/include/linux/jump_label.h:276:154: warning: expression result unused [-Wunused-value]
- `rt-busybox-effects-20261012-01/storage-native.log.gz`: /workspaces/repository/.build/u-cpu-image-172/source/include/linux/jump_label.h:292:154: warning: expression result unused [-Wunused-value]
- `rt-busybox-effects-20261012-01/caller-ir.log.gz`: !24702 = !DIDerivedType(tag: DW_TAG_member, name: "verified", scope: !24697, file: !16080, line: 1787, baseType: !13669, size: 1, offset: 25, flags: DIFlagBitField, extraData: i64 24)
- `rt-busybox-effects-20261012-01/caller-ir.log.gz`: !25791 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "fs_parse_result", file: !19284, line: 54, size: 128, elements: !25792)
- `rt-busybox-effects-20261012-01/caller-ir.log.gz`: !27281 = !DILocalVariable(name: "error", scope: !27262, file: !12458, line: 11, type: !54)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 182 regular files and read 118 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-effects-20261012-01/native/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-busybox-effects-20261012-01.tar.gz.001.csv](rt-busybox-effects-20261012-01.tar.gz.001.csv), [rt-busybox-effects-20261012-01.tar.gz.002.csv](rt-busybox-effects-20261012-01.tar.gz.002.csv).
