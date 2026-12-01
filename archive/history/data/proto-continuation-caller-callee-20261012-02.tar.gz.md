# proto-continuation-caller-callee-20261012-02.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-caller-callee-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/continuation-caller-callee/README.md](../../../experiments/proto/continuation-caller-callee/README.md):

> ```sh
> python3 experiments/proto/continuation-caller-callee/run.py --out results/<fresh-run>
> python3 experiments/proto/continuation-caller-callee/extract.py \
>   --raw results/proto-continuation-caller-callee-20261012-03 \
>   --failed results/proto-continuation-caller-callee-20261012-01 \
>   --caller-context results/proto-continuation-caller-callee-20261012-02
> ```

Recorded command/input/tool observations:

- `proto-continuation-caller-callee-20261012-02/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-caller-callee-20261012-02/ir-1.log.gz`: !51 = distinct !DICompileUnit(language: DW_LANG_C11, file: !52, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !53, retainedTypes: !194, globals: !3967, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-caller-callee-20261012-02/ir-1.log.gz`: !3973 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3974, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3975, retainedTypes: !4240, globals: !7631, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-caller-callee-20261012-02/ir-1.log.gz`: !3248 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3241, file: !67, line: 100, baseType: !3249, size: 64, offset: 128)
- `proto-continuation-caller-callee-20261012-02/ir-1.log.gz`: !4130 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-continuation-caller-callee-20261012-02/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-continuation-caller-callee-20261012-02/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-caller-callee-20261012-02/ir-1.log.gz`: !978 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !975, file: !879, line: 625, baseType: !195, size: 64, offset: 128)
- `proto-continuation-caller-callee-20261012-02/native/kernel.log.gz`: [    2.082240] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-continuation-caller-callee-20261012-02/native/kernel.log.gz`: [    2.102570] busybox (72) used greatest stack depth: 13808 bytes left
- `proto-continuation-caller-callee-20261012-02/native/kernel.log.gz`: [    2.164027] control (73) used greatest stack depth: 13680 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 84 regular files and read 47 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-caller-callee-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-caller-callee-20261012-02.tar.gz.001.csv](proto-continuation-caller-callee-20261012-02.tar.gz.001.csv).
