# proto-zone-order-call-boundary-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-zone-order-call-boundary-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/zone-order-call-boundary/README.md](../../../experiments/proto/archive/native-abi/zone-order-call-boundary/README.md):

> **Evidence.** Analysis, admission counts,
> BTF linkage, attempts, guest.
> Raw: `results/proto-zone-order-call-boundary-20261011/`; successful KVM
> loads are in `final-corrected/loads/`. Failed host attempts remain compressed.

Recorded command/input/tool observations:

- `proto-zone-order-call-boundary-20261011/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-zone-order-call-boundary-20261011/retry/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-zone-order-call-boundary-20261011/1-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-zone-order-call-boundary-20261011/publication-analysis.md.gz`: rejected. No program was attached or executed. This answers whether a caller
- `proto-zone-order-call-boundary-20261011/publication-analysis.md.gz`: `admission.csv` distinguishes rejected-object emitted load counts (178, 179,
- `proto-zone-order-call-boundary-20261011/publication-analysis.md.gz`: One KVM run made five stock verifier load attempts: two admitted and three
- `proto-zone-order-call-boundary-20261011/publication-analysis.md.gz`: | Object | Root verification | Caller order | Inner unroll | Root slots | Result | Processed | Total / peak states |
- `proto-zone-order-call-boundary-20261011/0-ir.log.gz`: !5204 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !5201, file: !161, line: 625, baseType: !50, size: 64, offset: 128)
- `proto-zone-order-call-boundary-20261011/0-ir.log.gz`: !6152 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !5941, file: !1097, line: 100, baseType: !6153, size: 64, offset: 128)
- `proto-zone-order-call-boundary-20261011/0-ir.log.gz`: !9149 = !DIDerivedType(tag: DW_TAG_member, name: "kswapd_failures", scope: !5043, file: !63, line: 1530, baseType: !5084, size: 32, offset: 31424)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 175 regular files and read 113 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-zone-order-call-boundary-20261011/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/publication-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/publication-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/publication-guest.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/1-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/4-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-zone-order-call-boundary-20261011.tar.gz.001.csv](proto-zone-order-call-boundary-20261011.tar.gz.001.csv).
