# p-native-null-formals-20261016

Recorded 2026-10-10 from `results/p-native-null-formals-20261016`. Run date 2026-10-16 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-null-formals-20261016/analysis.md](../../../experiments/p-asm-files/native-null-formals-20261016/analysis.md):

> Raw `results/p-native-null-formals-20261016/` holds compressed generation/control logs and the real KVM family output. The family runs the native adapters in guest userspace, not scheduler bodies. No timing study, full admission batch, new KOperation or verifier change. Canonical IR/BTF/images are borrowed. The old packet image is only the family host; RT must retain its current L1 substrate.

Recorded command/input/tool observations:

- `p-native-null-formals-20261016/host-family-native-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `p-native-null-formals-20261016/host-family-native-ir.log.gz`: !9 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-null-formals-20261016/host-family-source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-null-formals-20261016/full-catalog-initcall-symbols.log.gz`: ---------------- d TRACE_SYSTEM_MR_MEMORY_FAILURE
- `p-native-null-formals-20261016/full-catalog-initcall-symbols.log.gz`: ---------------- d TRACE_SYSTEM____GFP_NOFAIL_BIT
- `p-native-null-formals-20261016/null-family.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 328832 (timeout)
- `p-native-null-formals-20261016/full-catalog-initcall-symbols.log.gz`: ---------------- d TRACE_SYSTEM_THERMAL_TRIP_PASSIVE
- `p-native-null-formals-20261016/image-build/linux-zoffset-symbols.log.gz`: 0000000000337b50 t error
- `p-native-null-formals-20261016/null-family/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-null-formals-20261016/null-family/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 130 regular files and read 115 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-null-formals-20261016/continuation-callers.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-native-null-formals-20261016.001.csv](p-native-null-formals-20261016.001.csv).
