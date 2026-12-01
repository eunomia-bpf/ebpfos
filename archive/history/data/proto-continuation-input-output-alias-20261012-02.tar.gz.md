# proto-continuation-input-output-alias-20261012-02.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-input-output-alias-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-input-output-alias/analysis.md](../../../experiments/proto/archive/loops/continuation-input-output-alias/analysis.md):

> Attempt 01, `results/proto-continuation-input-output-alias-20261012-01/`, fails
> controller compilation because of misleading indentation in the case generator.
> Neither guest runs. Attempt 02, `results/proto-continuation-input-output-alias-20261012-02/`, fixes that formatting and completes both guests and the extraction.
> Attempts includes both. Raw compressed evidence contains frozen
> compiler/fixture sources, extracted source IR, native and BPF objects, compiler
> and stack logs, QEMU commands/serial output, all four verifier logs, full native
> and compiled memory images and ordered effect streams. The local raw scratch
> archives are read back exactly before their expanded files are removed after
> publication. No canonical IR, BTF or kernel image is copied.

Recorded command/input/tool observations:

- `proto-continuation-input-output-alias-20261012-02/ir-201.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-input-output-alias-20261012-02/ir-201.log.gz`: !54 = distinct !DICompileUnit(language: DW_LANG_C11, file: !55, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !56, retainedTypes: !198, globals: !3972, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-input-output-alias-20261012-02/ir-201.log.gz`: !3978 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3979, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3980, retainedTypes: !4245, globals: !7636, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-input-output-alias-20261012-02/ir-201.log.gz`: br i1 %76, label %call.return, label %child.failed, !dbg !406621
- `proto-continuation-input-output-alias-20261012-02/ir-201.log.gz`: child.failed:                                     ; preds = %child.check
- `proto-continuation-input-output-alias-20261012-02/ir-201.log.gz`: switch i64 %4, label %invalid.phase [
- `proto-continuation-input-output-alias-20261012-02/ir-201.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-input-output-alias-20261012-02/native/kernel.log.gz`: [    1.688942] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-continuation-input-output-alias-20261012-02/native/kernel.log.gz`: [    1.701485] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-continuation-input-output-alias-20261012-02/publication-status.log.gz`: M docs/lessons/generator-used-as-llvm-pass-plugin.md

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 98 regular files and read 59 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-input-output-alias-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-input-output-alias-20261012-02.tar.gz.001.csv](proto-continuation-input-output-alias-20261012-02.tar.gz.001.csv).
