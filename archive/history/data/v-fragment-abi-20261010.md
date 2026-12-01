# v-fragment-abi-20261010

Recorded 2026-10-10 from `results/v-fragment-abi-20261010`. Run date 2026-10-10 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v fragment abi 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `v-fragment-abi-20261010/legacy/packed-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-fragment-abi-20261010/legacy/packed-ir.log`: !12 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-fragment-abi-20261010/legacy/twice-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-fragment-abi-20261010/differential.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-fragment-abi-20261010/legacy/mismatch-link.log`: component unit source type mismatch: shared
- `v-fragment-abi-20261010/differential-native-abi.log`: {"entry": "v_fragment_mix", "paired_cases": 4096, "differences": 0, "distinct_results": 4094}
- `v-fragment-abi-20261010/host.log`: assert (out / 'source.bc').read_bytes() == (out / 'native-pass.bc').read_bytes()
- `v-fragment-abi-20261010/host-positions/native-ir.log`: !81 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !75, file: !7, line: 4, baseType: !13, size: 64, offset: 320)
- `v-fragment-abi-20261010/host-positions/lowered-ir.log`: !51 = !DILocalVariable(name: "result", scope: !37, file: !7, line: 80, type: !13)
- `v-fragment-abi-20261010/host-positions/lowered-ir.log`: !88 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !82, file: !7, line: 4, baseType: !13, size: 64, offset: 320)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](v-fragment-abi-20261010.001.csv) records compiler ABI-description controls for `v_fragment_mix`, including recovery of unused ordinary parameters next to complete scalar record fragments. It preserves an earlier host assertion and an incomplete BPF KVM attempt. Later host summaries report unchanged executable sections and preserved source layouts; the native-ABI differential summary reports no differences. Those summaries retain their own scope and explicit stock-admission claim. An incomplete guest attempt does not become a successful admission because a later host check passes.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 319 regular files and read 171 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-fragment-abi-20261010.001.csv](v-fragment-abi-20261010.001.csv).
