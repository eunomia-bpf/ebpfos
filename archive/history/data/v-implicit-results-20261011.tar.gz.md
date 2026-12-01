# v-implicit-results-20261011.tar.gz

Recorded 2026-10-10 from `results/v-implicit-results-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/IMPLICIT-INTEGER-RESULTS-20261011.md](../../../experiments/v-verifier/IMPLICIT-INTEGER-RESULTS-20261011.md):

> Key CSV. Raw: `results/v-implicit-results-20261011/`, compressed as `results/v-implicit-results-20261011.tar.gz`. Commands, verifier logs, attempted controls, consumed binaries and derived scoped IR are retained; canonical IR/BTF/images are referenced in place. Compiler: LLVM 18.1.3, BPF v3. Separate native Linux 7.1.8 #10 and approved typed-store Linux 7.1.8 #1; exact image/plugin hashes are in the CSV. The earlier compiler dependency snapshot was captured after builds, not as a coherent pre-build freeze; actual consumed binaries are retained.

Recorded command/input/tool observations:

- `v-implicit-results-20261011/bounded-host/first-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-implicit-results-20261011/bounded-host/first-ir.log`: !13 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-implicit-results-20261011/bounded-host/read-profile-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-implicit-results-20261011/differential-bounded/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -ENOSPC
- `v-implicit-results-20261011/differential-bounded/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -ENOSPC
- `v-implicit-results-20261011/bounded-host/first-ir.log`: source_filename = "/workspaces/repository/experiments/v-verifier/implicit-result-control.c"
- `v-implicit-results-20261011/bounded-host/first-ir.log`: call fastcc void @implicit_result(ptr dead_on_unwind nonnull writable align 8 %4, ptr noundef nonnull %3, i64 noundef %10), !dbg !47
- `v-implicit-results-20261011/bounded-host/first-ir.log`: attributes #3 = { nofree noinline norecurse nosync nounwind memory(read, argmem: readwrite, inaccessiblemem: none) uwtable "ebpfos.integer.result"="sret:bytes24" "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
- `v-implicit-results-20261011/wk-selected-rows.json`: [3].own_body_admitted=false
- `v-implicit-results-20261011/wk-selected-rows.json`: [3].own_body_verdict=not_checked
- `v-implicit-results-20261011/wk-selected-rows.json`: [3].verdict_cache_key=a9b93db4df851e75e99f8c0aef4aeb34f0dd9f731cde8bcb58b976bb8811231b

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 509 regular files and read 238 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-implicit-results-20261011.tar.gz.001.csv](v-implicit-results-20261011.tar.gz.001.csv).
