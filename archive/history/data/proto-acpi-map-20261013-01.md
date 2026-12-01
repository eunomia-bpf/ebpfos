# proto-acpi-map-20261013-01

Recorded 2026-10-10 from `results/proto-acpi-map-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/acpi-map-verified-steps/analysis.md](../../../experiments/proto/archive/loops/acpi-map-verified-steps/analysis.md):

> `results/proto-acpi-map-20261013-01/` retains the initial matching run.
> Review finds that 117 UINT_MAX fixtures violate the source's retained
> `zext nneg i32` assumption. Their 234 compiled comparisons remain diagnostic
> only. The final run changes only that fixture value to INT_MAX and rebuilds
> both guests. initial-native.csv marks the original input
> domain; code-comparison.csv confirms unchanged executable
> and relocation sections for native and all three BPF source objects. Matching
> out-of-domain observations cannot establish source equivalence. The final
> 936 comparisons all satisfy the retained size fact; no instruction flag is
> removed and no result depends on broadening the source domain.

Recorded command/input/tool observations:

- `proto-acpi-map-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-acpi-map-20261013-01/ir-16.log.gz`: !36 = distinct !DICompileUnit(language: DW_LANG_C11, file: !37, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !38, retainedTypes: !180, globals: !3956, splitDebugInlining: false, nameTableKind: None)
- `proto-acpi-map-20261013-01/ir-16.log.gz`: !3962 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3963, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3964, retainedTypes: !4229, globals: !7620, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-acpi-map-20261013-01/ir-16.log.gz`: !3237 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3230, file: !53, line: 100, baseType: !3238, size: 64, offset: 128)
- `proto-acpi-map-20261013-01/ir-16.log.gz`: !4119 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-acpi-map-20261013-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-acpi-map-20261013-01/work/sources/acpi-map-verified-steps/control.cpp", "/workspaces/repository/results/proto-acpi-map-20261013-01/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-acpi-map-20261013-01/work/control"], "rc": 0}
- `proto-acpi-map-20261013-01/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-acpi-map-20261013-01/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-acpi-map-20261013-01/native/kernel.log.gz`: [    1.480355] kwatchdog (69) used greatest stack depth: 15080 bytes left
- `proto-acpi-map-20261013-01/native/kernel.log.gz`: [    1.485144] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-acpi-map-20261013-01/native/kernel.log.gz`: [    1.499816] busybox (70) used greatest stack depth: 13848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 75 regular files and read 47 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-acpi-map-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-map-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-map-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-acpi-map-20261013-01.001.csv](proto-acpi-map-20261013-01.001.csv).
