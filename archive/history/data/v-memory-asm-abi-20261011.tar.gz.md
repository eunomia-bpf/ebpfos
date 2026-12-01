# v-memory-asm-abi-20261011.tar.gz

Recorded 2026-10-10 from `results/v-memory-asm-abi-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/ASSEMBLY-MEMORY-ABI-20261011.md](../../../experiments/v-verifier/ASSEMBLY-MEMORY-ABI-20261011.md):

> Key CSV, paired observations. Raw `results/v-memory-asm-abi-20261011/`, compressed as `results/v-memory-asm-abi-20261011.tar.gz`: matching compiler sources/binaries, frozen WK plugins, scoped stage logs, executed artifacts and guest/verifier output. Canonical inputs and images were read in place.

Recorded command/input/tool observations:

- `v-memory-asm-abi-20261011/host-final/control-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-memory-asm-abi-20261011/host-final/control-ir.log`: !18 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-memory-asm-abi-20261011/differential-missing-btf/bpf-instructions.log`: 0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/results/v-memory-asm-abi-20261011/tools/assembly.so -load-pass-plugin /workspaces/repository/results/v-memory-asm-abi-20261011/tools/kop-bindings.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/.build/v-memory-asm-abi-20261011/differential/bpf.bc -o /workspaces/repository/.build/v-memory-asm-abi-20261011/differential/instructions.bc

Observed results (source statements, including failed attempts):

- `v-memory-asm-abi-20261011/host-final/unknown-assembly-check.log`: error: unlowered x86 assembly: MC assembly: caller template did not assemble in apply
- `v-memory-asm-abi-20261011/differential-missing-btf/bpf-instructions.log`: LLVM ERROR: EBPFOS_TYPE_BTF required for KOperation bindings
- `v-memory-asm-abi-20261011/control-baseline.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-memory-asm-abi-20261011/wk-selection.json`: selected[0].own_body_admitted=true
- `v-memory-asm-abi-20261011/wk-selection.json`: selected[0].own_body_verdict=admitted
- `v-memory-asm-abi-20261011/control-candidate.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-memory-asm-abi-20261011/kallsyms-baseline-codegen.log`: error: kernel-src/kernel/kallsyms.c:629:12: in function update_iter i32 (ptr, i64): 0x619bdd659440: i64 = GlobalAddress<ptr @ftrace_mod_get_kallsym> 0, kernel-src/kernel/kallsyms.c:629:12 @[ kernel-src/kernel/kallsyms.c:713:6 @[ kernel-src/kernel/kallsyms.c:728:10 ] ] too many arguments
- `v-memory-asm-abi-20261011/perf-candidate-assembly-requirements.log`: error: unlowered x86 assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI in bpf_perf_link_fill_link_info at line 2162159304

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,998 regular files and read 303 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-memory-asm-abi-20261011/baseline-compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-memory-asm-abi-20261011/baseline-compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-memory-asm-abi-20261011/compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-memory-asm-abi-20261011/compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-memory-asm-abi-20261011.tar.gz.001.csv](v-memory-asm-abi-20261011.tar.gz.001.csv), [v-memory-asm-abi-20261011.tar.gz.002.csv](v-memory-asm-abi-20261011.tar.gz.002.csv), [v-memory-asm-abi-20261011.tar.gz.003.csv](v-memory-asm-abi-20261011.tar.gz.003.csv), [v-memory-asm-abi-20261011.tar.gz.004.csv](v-memory-asm-abi-20261011.tar.gz.004.csv), [v-memory-asm-abi-20261011.tar.gz.005.csv](v-memory-asm-abi-20261011.tar.gz.005.csv).
