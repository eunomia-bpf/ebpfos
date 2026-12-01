# v-constant-pointer-20261011.tar.gz

Recorded 2026-10-10 from `results/v-constant-pointer-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/CONSTANT-POINTER-ABI-20261011.md](../../../experiments/v-verifier/CONSTANT-POINTER-ABI-20261011.md):

> Key data and
> all paired observations cite
> `results/v-constant-pointer-20261011/`, compressed as the adjacent `.tar.gz`:
> build commands/sources, failed and passing host checks, coherent subset inputs,
> lowering logs, executed artifacts, both guest logs and raw verifier output.
> Canonical IR/BTF/images are referenced in place.

Recorded command/input/tool observations:

- `v-constant-pointer-20261011/host/null-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-constant-pointer-20261011/host/null-ir.log`: !16 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-constant-pointer-20261011/host/repeat-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-constant-pointer-20261011/duplicate-extraction.log`: error: Linking globals named 'uniproc_patched': symbol multiply defined!
- `v-constant-pointer-20261011/host-final/summary.json`: linker_refuses_remaining_source_type_mismatch=true
- `v-constant-pointer-20261011/control-final-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-constant-pointer-20261011/differential/bpf-kvm.log`: ADMITTED btf=13 functions=11 globals=7 instructions=273
- `v-constant-pointer-20261011/differential/stock-verifier.log`: processed 322 insns (limit 1000000) max_states_per_insn 1 total_states 20 peak_states 20 mark_read 0
- `v-constant-pointer-20261011/host-final/unprepared-ir.log`: !320 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !314, file: !3, line: 142, baseType: !5, size: 64, offset: 320)
- `v-constant-pointer-20261011/host-final/wrong-link.log`: component unit source type mismatch: __ebpfos_null_args_eight_optional_outputs_4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 228 regular files and read 127 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-constant-pointer-20261011.tar.gz.001.csv](v-constant-pointer-20261011.tar.gz.001.csv).
