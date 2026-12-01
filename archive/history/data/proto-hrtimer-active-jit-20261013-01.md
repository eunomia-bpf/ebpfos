# proto-hrtimer-active-jit-20261013-01

Recorded 2026-10-10 from `results/proto-hrtimer-active-jit-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto hrtimer active jit 20261013 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-hrtimer-active-jit-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-hrtimer-active-jit-20261013-01/ir-16.log.gz`: !36 = distinct !DICompileUnit(language: DW_LANG_C11, file: !37, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !38, retainedTypes: !180, globals: !3957, splitDebugInlining: false, nameTableKind: None)
- `proto-hrtimer-active-jit-20261013-01/ir-16.log.gz`: !3963 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3964, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3965, retainedTypes: !4230, globals: !7621, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-hrtimer-active-jit-20261013-01/ir-16.log.gz`: !3238 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3231, file: !53, line: 100, baseType: !3239, size: 64, offset: 128)
- `proto-hrtimer-active-jit-20261013-01/ir-16.log.gz`: !4120 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-hrtimer-active-jit-20261013-01/landed-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/proto-hrtimer-active-jit-20261013-01/work/assembly.so", "-passes=p-x86-lower,verify", "/workspaces/repository/results/proto-hrtimer-active-jit-20261013-01/work/source.bc", "-o", "/workspaces/repository/results/proto-hrtimer-active-jit-20261013-01/work/lowered.bc"], "rc": 0}
- `proto-hrtimer-active-jit-20261013-01/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-hrtimer-active-jit-20261013-01/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-hrtimer-active-jit-20261013-01/compiled/control.log.gz`: libbpf: failed to load object '/1.o'
- `proto-hrtimer-active-jit-20261013-01/native/kernel.log.gz`: [    1.835433] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-hrtimer-active-jit-20261013-01/native/kernel.log.gz`: [    1.846612] busybox (68) used greatest stack depth: 13848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-hrtimer-active-jit-20261013-01/compiled/permanent-odd.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hrtimer-active-jit-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-hrtimer-active-jit-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-hrtimer-active-jit-20261013-01.001.csv](proto-hrtimer-active-jit-20261013-01.001.csv).
