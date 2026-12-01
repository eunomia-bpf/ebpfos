# proto-zone-order-call-boundary-20261011

Recorded 2026-10-10 from `results/proto-zone-order-call-boundary-20261011`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto zone order call boundary 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-zone-order-call-boundary-20261011/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-zone-order-call-boundary-20261011/1-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-zone-order-call-boundary-20261011/0-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-zone-order-call-boundary-20261011/lesson-before-cloned-retained-debug-scopes.md.gz`: On 2026-10-05, a51b063a diagnosed LLVM 18.1.3 DwarfDebug::endFunctionImpl crashes in tlb_flush_mmu and create_init_stack_vma after a boot-feature fold. Foreign retained scopes changed the scope vector while LLVM iterated it. Remapping tuples to the clone preserved local variables, labels, locations and BTF; 08be9d61 separately preserved source metadata during ABI scope repair. Both roots then emitted and failed later stock KVM checks, zero admissions. The incremental repaired census was 871/146 ordinary admissions, reusing 1,029 earlier rows; its sole new admission was probe-only and source-bearing admissions fell 79→77. Raw: result
- `proto-zone-order-call-boundary-20261011/lesson-before-cloned-retained-debug-scopes.md.gz`: The [recovered October 4 Q archive](https://github.com/eunomia-bpf/ebpfos/blob/ab192b244a23d8665d483afd9e0b6d01bfef969b/docs/history/data/q-feature-effect-canonical-20261004.tar.gz.md) separates the initial feature-only census from the two repaired loads. All 1,031 rows in each named table agree on stage outcomes except these two roots: compilation recovers 869→871, admissions stay 146. The other 1,029 outcomes are reused, so this is an incremental repaired census. The [guest extract](../history/data/q-feature-effect-canonical-20261004.tar.gz.guest-and-attempts.csv) identifies the actual later failures: stock denial of `flush_tlb_mm
- `proto-zone-order-call-boundary-20261011/lesson-before-cloned-retained-debug-scopes.md.gz`: On 2026-10-10, replacing only the subprogram and instruction locations of an LLVM CodeExtractor predicate left inlined variables and loop locations owned by its earlier scope. LLVM verification rejected the ACPI extraction. The existing `rebaseDebugSubprogram` remaps the full ownership graph and preserves the source debug inventory with the physical helper prototype. Bare-IR host controls also exposed a missing Debug Info Version flag; generating that flag keeps the new prototype from being discarded on re-read. Final host checks retain metadata and are idempotent; the real KVM control independently admits its outlined predicate. Ev
- `proto-zone-order-call-boundary-20261011/final/0-ir.log.gz`: !5204 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !5201, file: !161, line: 625, baseType: !50, size: 64, offset: 128)
- `proto-zone-order-call-boundary-20261011/final/0-ir.log.gz`: !6152 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !5941, file: !1097, line: 100, baseType: !6153, size: 64, offset: 128)
- `proto-zone-order-call-boundary-20261011/final/0-ir.log.gz`: !9149 = !DIDerivedType(tag: DW_TAG_member, name: "kswapd_failures", scope: !5043, file: !63, line: 1530, baseType: !5084, size: 32, offset: 31424)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 193 regular files and read 99 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-zone-order-call-boundary-20261011/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/1-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-zone-order-call-boundary-20261011/4-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-zone-order-call-boundary-20261011.001.csv](proto-zone-order-call-boundary-20261011.001.csv).
