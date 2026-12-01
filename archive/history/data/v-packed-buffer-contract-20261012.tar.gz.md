# v-packed-buffer-contract-20261012.tar.gz

Recorded 2026-10-10 from `results/v-packed-buffer-contract-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/PACKED-BUFFER-CONTRACTS-20261012.md](../../../experiments/v-verifier/PACKED-BUFFER-CONTRACTS-20261012.md):

> # Packed buffer contracts
>
> Raw: `results/v-packed-buffer-contract-20261012/`; key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Remap byte-count annotations with the physical scalar-packet ABI; refuse counts moved into packet storage | Original gains pending WK; generic `packed_span` changes from caller rejection to independently admitted | 2,048 separate-native KVM observations, zero differences |

Recorded command/input/tool observations:

- `v-packed-buffer-contract-20261012/abi-host/ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !13, splitDebugInlining: false, nameTableKind: None)
- `v-packed-buffer-contract-20261012/abi-host/ir.log.gz`: !23 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-packed-buffer-contract-20261012/abi-host/empty-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-packed-buffer-contract-20261012/abi-host/width-link.log.gz`: component unit ABI mismatch: shared
- `v-packed-buffer-contract-20261012/abi-host/empty-missing-refusal.log.gz`: error: <unknown>:0:0: in function v_empty_arguments i64 (ptr, ptr, ptr, ptr, i64, i64, i1): stack arguments are not supported
- `v-packed-buffer-contract-20261012/abi-host/ir.log.gz`: !34 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !28, file: !6, line: 4, baseType: !5, size: 64, offset: 320)
- `v-packed-buffer-contract-20261012/abi-host/ir.log.gz`: !94 = distinct !DISubprogram(name: "seven_pointer_result", scope: !6, file: !6, line: 636, type: !95, scopeLine: 637, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !97)
- `v-packed-buffer-contract-20261012/previous-differential/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-packed-buffer-contract-20261012/previous-differential/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-packed-buffer-contract-20261012/previous-differential/bpf-kvm.log.gz`: libbpf: failed to load object '/program.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 180 regular files and read 122 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-packed-buffer-contract-20261012.tar.gz.001.csv](v-packed-buffer-contract-20261012.tar.gz.001.csv).
