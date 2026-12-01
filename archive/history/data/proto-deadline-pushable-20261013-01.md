# proto-deadline-pushable-20261013-01

Recorded 2026-10-10 from `results/proto-deadline-pushable-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/deadline-pushable-verified-steps/analysis.md](../../../experiments/proto/archive/loops/deadline-pushable-verified-steps/analysis.md):

> `results/proto-deadline-pushable-20261013-01/` retains frozen sources, unchanged
> shared cut, the existing WK assembly plugin, derived IR/objects, commands,
> native disassembly, source loop analysis and compressed KVM output. Two
> separate four-vCPU, 1-GiB guests use the existing #63 dirty image identified
> in the README and command records. It differs from pristine upstream and
> WK's current L1 image. Verifier/JIT and budgets remain unchanged. Only the
> selected recursive unit is compiled; no whole-image batch runs.

Recorded command/input/tool observations:

- `proto-deadline-pushable-20261013-01/lowered-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !145, globals: !3928, splitDebugInlining: false, nameTableKind: None)
- `proto-deadline-pushable-20261013-01/lowered-ir.log.gz`: !3934 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3935, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3936, retainedTypes: !4201, globals: !7592, splitDebugInlining: false, nameTableKind: None)
- `proto-deadline-pushable-20261013-01/lowered-ir.log.gz`: !7595 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7596, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !7597, retainedTypes: !16325, globals: !16757, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-deadline-pushable-20261013-01/lowered-ir.log.gz`: !3209 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3202, file: !17, line: 100, baseType: !3210, size: 64, offset: 128)
- `proto-deadline-pushable-20261013-01/lowered-ir.log.gz`: !4091 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-deadline-pushable-20261013-01/landed-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/proto-deadline-pushable-20261013-01/work/assembly.so", "-passes=p-x86-lower,verify", "/workspaces/repository/results/proto-deadline-pushable-20261013-01/work/source.bc", "-o", "/workspaces/repository/results/proto-deadline-pushable-20261013-01/work/lowered.bc"], "rc": 0}
- `proto-deadline-pushable-20261013-01/lowered-ir.log.gz`: !935 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !932, file: !836, line: 625, baseType: !147, size: 64, offset: 128)
- `proto-deadline-pushable-20261013-01/native/kernel.log.gz`: [    1.627542] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-deadline-pushable-20261013-01/native/kernel.log.gz`: [    1.632727] busybox (70) used greatest stack depth: 13808 bytes left
- `proto-deadline-pushable-20261013-01/native/kernel.log.gz`: [    1.678728] control (74) used greatest stack depth: 13680 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 90 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-deadline-pushable-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-deadline-pushable-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-deadline-pushable-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-deadline-pushable-20261013-01.001.csv](proto-deadline-pushable-20261013-01.001.csv).
