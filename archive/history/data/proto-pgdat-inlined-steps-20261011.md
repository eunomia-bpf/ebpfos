# proto-pgdat-inlined-steps-20261011

Recorded 2026-10-10 from `results/proto-pgdat-inlined-steps-20261011`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/pgdat-inlined-steps/README.md](../../../experiments/proto/archive/native-abi/pgdat-inlined-steps/README.md):

> Analysis and 15 adjacent CSVs cite
> `results/proto-pgdat-inlined-steps-20261011/`, including both host failures.
> The extracts total less than 1 MB; compressed raw is retained. No whole-image
> batch, product change, canonical artifact copy or timing study.

Recorded command/input/tool observations:

- `proto-pgdat-inlined-steps-20261011/attempt-3/3-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-pgdat-inlined-steps-20261011/attempt-3/3-ir.log.gz`: !8 = distinct !DICompileUnit(language: DW_LANG_C11, file: !9, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-pgdat-inlined-steps-20261011/attempt-3/3-ir.log.gz`: !21 = distinct !DICompileUnit(language: DW_LANG_C11, file: !22, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-pgdat-inlined-steps-20261011/extract-review.log.gz`: "verdict": "rejected",
- `proto-pgdat-inlined-steps-20261011/px2-loop-proof-work-before.md.gz`: On 2026-10-10 [8fb4b341](https://github.com/eunomia-bpf/ebpfos/commit/8fb4b341) tested eight fixtures with LLVM 18.1.3/BPF v3 against canonical stock `2d3e88d9f` in KVM. Unconstrained-count, recurrence and sentinel walks (12, 10 and 15 instructions) rejected at 1,000,001 processed instructions. Fixed/clamped counts, right-shifts and bounded retries loaded. Shape fixtures were load-only; accepted cases had named global success, and rejected log tails omitted the named start messages. [The report](../../../experiments/proto/archive/loops/loop-shapes/README.md) and `results/proto-loop-shapes-20261010/` retain the logs and state statistics.
- `proto-pgdat-inlined-steps-20261011/extract-review.log.gz`: "summary": [
- `proto-pgdat-inlined-steps-20261011/extract-review.log.gz`: "true_results": 1210,
- `proto-pgdat-inlined-steps-20261011/extract-review.log.gz`: "processed": 143376,
- `proto-pgdat-inlined-steps-20261011/attempt-1/input-ir.log.gz`: !19672 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !19669, file: !273, line: 625, baseType: !16, size: 64, offset: 128)
- `proto-pgdat-inlined-steps-20261011/attempt-1/input-ir.log.gz`: !20620 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !20409, file: !1186, line: 100, baseType: !20621, size: 64, offset: 128)
- `proto-pgdat-inlined-steps-20261011/attempt-1/input-ir.log.gz`: !23617 = !DIDerivedType(tag: DW_TAG_member, name: "kswapd_failures", scope: !19511, file: !85, line: 1530, baseType: !19552, size: 32, offset: 31424)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 207 regular files and read 125 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-pgdat-inlined-steps-20261011/publication-contents.json.gz: scalar experiments/proto/archive/native-abi/pgdat-inlined-steps/commands.csv too large for a key-data record
- proto-pgdat-inlined-steps-20261011/publication-contents.json.gz: scalar experiments/proto/archive/native-abi/pgdat-inlined-steps/native-cases.csv too large for a key-data record
- proto-pgdat-inlined-steps-20261011/publication-contents.json.gz: scalar experiments/proto/archive/native-abi/pgdat-inlined-steps/shape.cpp too large for a key-data record
- proto-pgdat-inlined-steps-20261011/attempt-3/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-pgdat-inlined-steps-20261011/attempt-3/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-pgdat-inlined-steps-20261011/attempt-3/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-pgdat-inlined-steps-20261011/attempt-3/1-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-pgdat-inlined-steps-20261011/attempt-3/4-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-pgdat-inlined-steps-20261011.001.csv](proto-pgdat-inlined-steps-20261011.001.csv).
