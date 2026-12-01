# proto-acpi-argument-20261013-01.tar.gz

Recorded 2026-10-10 from `results/proto-acpi-argument-20261013-01.tar.gz`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/acpi-argument-local-prefix-boundary/README.md](../../../experiments/proto/acpi-argument-local-prefix-boundary/README.md):

> ```sh
> python3 experiments/proto/acpi-argument-local-prefix-boundary/run.py --out results/<fresh-run>
> python3 experiments/proto/acpi-argument-local-prefix-boundary/extract.py --raw results/proto-acpi-argument-20261013-02 --prior results/proto-acpi-argument-20261013-01
> ```

Recorded command/input/tool observations:

- `proto-acpi-argument-20261013-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-acpi-argument-20261013-01/ir-0.log.gz`: !372 = distinct !DICompileUnit(language: DW_LANG_C11, file: !373, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !374, globals: !378, splitDebugInlining: false, nameTableKind: None)
- `proto-acpi-argument-20261013-01/ir-0.log.gz`: !401 = distinct !DICompileUnit(language: DW_LANG_C11, file: !402, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !403, retainedTypes: !10484, globals: !10530, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-acpi-argument-20261013-01/shape-1.log.gz`: LLVM ERROR: Unexpected spill user
- `proto-acpi-argument-20261013-01/ir-0.log.gz`: !4623 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !4613, file: !794, line: 1318, baseType: !1372, size: 8, offset: 392)
- `proto-acpi-argument-20261013-01/ir-0.log.gz`: br i1 %0, label %invalid, label %capture, !dbg !2338604
- `proto-acpi-argument-20261013-01/ir-0.log.gz`: invalid:                                          ; preds = %guard
- `proto-acpi-argument-20261013-01/native/kernel.log.gz`: [    2.263019] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-acpi-argument-20261013-01/native/kernel.log.gz`: [    2.279790] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-acpi-argument-20261013-01/native/kernel.log.gz`: [    2.296439] busybox (73) used greatest stack depth: 13808 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 56 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-acpi-argument-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-acpi-argument-20261013-01/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-acpi-argument-20261013-01.tar.gz.001.csv](proto-acpi-argument-20261013-01.tar.gz.001.csv), [proto-acpi-argument-20261013-01.tar.gz.002.csv](proto-acpi-argument-20261013-01.tar.gz.002.csv).
