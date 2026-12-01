# v-reader-registers-20261009.tar.gz

Recorded 2026-10-10 from `results/v-reader-registers-20261009.tar.gz`. Run date 2026-10-09 (name); workstream V; stored allocation 102,256,640 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Reader-register regression raw: `results/v-reader-registers-20261009.tar.gz`
> (four WK failures and repaired compilations, focused exclusions, parser failure,
> existing native/eBPF KVM control, commands and tested compiler binaries). Native
> uses canonical Linux #10; eBPF execution uses existing #108. Canonical assets
> are referenced only; whole-image admission remains WK's measurement.

Recorded command/input/tool observations:

- `v-reader-registers-20261009/unused-register-tests/changed-prepared-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-reader-registers-20261009/unused-register-tests/changed-prepared-ir.log`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-reader-registers-20261009/unused-register-tests/source-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-reader-registers-20261009/parser-repaired-kvm-fixed/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-reader-registers-20261009/parser-repaired-kvm-fixed/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-reader-registers-20261009/parser-repaired-kvm-fixed/bpf-kvm.log`: libbpf: failed to load object '/program.o'
- `v-reader-registers-20261009.tar.gz:artifact-counts`: member_bytes=224157263
- `v-reader-registers-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=9
- `v-reader-registers-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=25

The extract contains 2,326 observation/field/table rows from 37 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 277 regular files and read 154 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-reader-registers-20261009.tar.gz.001.csv](v-reader-registers-20261009.tar.gz.001.csv).
