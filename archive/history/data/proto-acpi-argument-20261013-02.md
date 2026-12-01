# proto-acpi-argument-20261013-02

Recorded 2026-10-10 from `results/proto-acpi-argument-20261013-02`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto acpi argument 20261013 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-acpi-argument-20261013-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-acpi-argument-20261013-02/ir-0.log.gz`: !372 = distinct !DICompileUnit(language: DW_LANG_C11, file: !373, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !374, globals: !378, splitDebugInlining: false, nameTableKind: None)
- `proto-acpi-argument-20261013-02/ir-0.log.gz`: !401 = distinct !DICompileUnit(language: DW_LANG_C11, file: !402, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !403, retainedTypes: !10484, globals: !10530, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-acpi-argument-20261013-02/ir-0.log.gz`: !4623 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !4613, file: !794, line: 1318, baseType: !1372, size: 8, offset: 392)
- `proto-acpi-argument-20261013-02/ir-0.log.gz`: !5518 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !1909, file: !435, line: 100, baseType: !5519, size: 64, offset: 128)
- `proto-acpi-argument-20261013-02/ir-0.log.gz`: br i1 %0, label %invalid, label %capture, !dbg !2338604
- `proto-acpi-argument-20261013-02/ir-0.log.gz`: invalid:                                          ; preds = %guard
- `proto-acpi-argument-20261013-02/ir-0.log.gz`: !1325 = !DIDerivedType(tag: DW_TAG_member, name: "skc_bypass_prot_mem", scope: !1283, file: !1280, line: 183, baseType: !392, size: 1, offset: 159, flags: DIFlagBitField, extraData: i64 152)
- `proto-acpi-argument-20261013-02/source-ir.log.gz`: !2337242 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !2337235, file: !569, line: 100, baseType: !2337243, size: 64, offset: 128)
- `proto-acpi-argument-20261013-02/source-ir.log.gz`: !2338283 = !DIEnumerator(name: "INSN_MMIO_DECODE_FAILED", value: 0)
- `proto-acpi-argument-20261013-02/shape-build.log.gz`: /workspaces/repository/results/proto-acpi-argument-20261013-02/work/sources/acpi-argument-local-prefix-boundary/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-acpi-argument-20261013-02.001.csv](proto-acpi-argument-20261013-02.001.csv), [proto-acpi-argument-20261013-02.002.csv](proto-acpi-argument-20261013-02.002.csv).
