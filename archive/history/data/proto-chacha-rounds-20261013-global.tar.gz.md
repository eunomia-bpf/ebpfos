# proto-chacha-rounds-20261013-global.tar.gz

Recorded 2026-10-10 from `results/proto-chacha-rounds-20261013-global.tar.gz`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/chacha-round-verification/README.md](../../../experiments/proto/archive/native-abi/chacha-round-verification/README.md):

> A split must retain the original cached word snapshot and defer source stores
> until the same exit. Separately checking the step also avoids repeatedly
> checking it at every group call. Source ownership, caller count contracts,
> private state placement, live context and replacement through resumption remain
> open. There is no full-run admission gain or BusyBox execution result.
>
> Analysis and adjacent small CSVs retain the two attempts.
> Compressed raw remains under `results/proto-chacha-rounds-20261013/` and
> `results/proto-chacha-rounds-20261013-global/`. Reproduce the corrected form:
>
> ```sh
> python3 experiments/proto/archive/native-abi/chacha-round-verification/run.py --out results/<new-run>
> python3 experiments/proto/archive/native-abi/chacha-round-verification/extract.py --raw results/<new-run>
> ```

Recorded command/input/tool observations:

- `proto-chacha-rounds-20261013-global/ir-outlined.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-chacha-rounds-20261013-global/ir-outlined.log.gz`: !33 = distinct !DICompileUnit(language: DW_LANG_C11, file: !34, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !35, retainedTypes: !177, globals: !3954, splitDebugInlining: false, nameTableKind: None)
- `proto-chacha-rounds-20261013-global/ir-outlined.log.gz`: !3960 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3961, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3962, retainedTypes: !4227, globals: !7618, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-chacha-rounds-20261013-global/ir-outlined.log.gz`: !3235 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3228, file: !49, line: 100, baseType: !3236, size: 64, offset: 128)
- `proto-chacha-rounds-20261013-global/ir-outlined.log.gz`: !4117 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-chacha-rounds-20261013-global/ir-outlined.log.gz`: br i1 %0, label %invalid, label %dispatch, !dbg !406513
- `proto-chacha-rounds-20261013-global/ir-outlined.log.gz`: invalid:                                          ; preds = %dispatch, %guard
- `proto-chacha-rounds-20261013-global/ir-outlined.log.gz`: switch i64 %285, label %invalid [
- `proto-chacha-rounds-20261013-global/native/kernel.log.gz`: [    2.005981] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-chacha-rounds-20261013-global/native/kernel.log.gz`: [    2.034293] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-chacha-rounds-20261013-global/native/kernel.log.gz`: [    2.066761] control (74) used greatest stack depth: 13840 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 113 regular files and read 71 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-chacha-rounds-20261013-global/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-chacha-rounds-20261013-global/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-chacha-rounds-20261013-global/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-chacha-rounds-20261013-global.tar.gz.001.csv](proto-chacha-rounds-20261013-global.tar.gz.001.csv).
