# v-private-pointer-projection-20261009.tar.gz

Recorded 2026-10-10 from `results/v-private-pointer-projection-20261009.tar.gz`. Run date 2026-10-09 (name); workstream V; stored allocation 28,327,936 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Private-pointer raw: `results/v-private-pointer-projection-20261009.tar.gz`
> (focused source/prototype comparison, four regression compilations, exclusions,
> separate KVM logs, baseline rejection, initial static-root diagnostic and tested
> sources/binaries). Compiler source base `a6bd9913`; native image #10, eBPF #108;
> canonical assets referenced only. Admission awaits WK; completed build removed.

Recorded command/input/tool observations:

- `v-type-followup-20261009/host-final-verified/annotated_cell-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `v-type-followup-20261009/host-final-verified/annotated_cell-ir.log`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-type-followup-20261009/host-final-verified/baseline-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-type-followup-20261009/kvm-baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-type-followup-20261009/kvm-baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-type-followup-20261009/compiler/wk-identity.json.gz`: compiler.loop-counts.so=87d2925b66827b7f2bae5f3d089c838d95b340268aa3b6ecad0076d60f54c0cb
- `v-type-followup-20261009/control-baseline-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-type-followup-20261009/control-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-private-pointer-projection-20261009.tar.gz:artifact-counts`: member_bytes=63217942
- `v-private-pointer-projection-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=23
- `v-private-pointer-projection-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=9

The extract contains 1,713 observation/field/table rows from 16 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 249 regular files and read 121 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-private-pointer-projection-20261009.tar.gz.001.csv](v-private-pointer-projection-20261009.tar.gz.001.csv).
