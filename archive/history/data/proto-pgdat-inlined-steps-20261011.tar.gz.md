# proto-pgdat-inlined-steps-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-pgdat-inlined-steps-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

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
- `proto-pgdat-inlined-steps-20261011/attempt-3/input-ir.log.gz`: !1481 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !1243, file: !1186, line: 100, baseType: !1482, size: 64, offset: 128)
- `proto-pgdat-inlined-steps-20261011/extract-review.log.gz`: "summary": [
- `proto-pgdat-inlined-steps-20261011/extract-review.log.gz`: "true_results": 1210,
- `proto-pgdat-inlined-steps-20261011/extract-review.log.gz`: "processed": 143376,
- `proto-pgdat-inlined-steps-20261011/static-helper-scratch-allocation-before.md.gz`: Moving proven original static allocas preserves their source lifetime and costs a small compiler change; it retains normal stock frame limits. Hoisting originally conditional or variable allocations changes storage behavior and is excluded. Shared map scratch adds nesting, IRQ and ownership obligations. Inlining everything can increase frames and proof work. None supplies the missing callee or a performance result; today's compiled-call design still needs faithful ABI storage. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-b
- `proto-pgdat-inlined-steps-20261011/static-helper-scratch-allocation-before.md.gz`: Compile conditional and loop callsites, inspect alloca placement after inlining, and measure the resulting frame. Separate an unsupported dynamic allocation from an oversized static frame.
- `proto-pgdat-inlined-steps-20261011/static-helper-scratch-allocation-before.md.gz`: Inspect the first block after ABI cloning and again after inlining. Pair original-entry fixed allocations with conditional and variable-size negative controls, then retain the next real loader/verifier result. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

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

CSV extracts: [proto-pgdat-inlined-steps-20261011.tar.gz.001.csv](proto-pgdat-inlined-steps-20261011.tar.gz.001.csv).
