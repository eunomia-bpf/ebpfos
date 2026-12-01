# rt-compiled-load-20261012-05.tar.gz

Recorded 2026-10-10 from `results/rt-compiled-load-20261012-05.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/load-analysis.md](../../archive/experiments/rt-component-runtime/load-analysis.md):

> Run 04 and
> run 05 complete native loads and
> 128 source calls but falsely count seven descriptor failures. The info-query
> API reports EBADFD for these closed references, rather than the test's assumed
> EBADF. Run 06 retains that exact
> diagnostic. The corrected test uses `fcntl(F_GETFD)`, whose EBADF result tests
> descriptor lifetime directly. Failed observations are not relabeled as passes.

Recorded command/input/tool observations:

- `rt-compiled-load-20261012-05/entry-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !46, splitDebugInlining: false, nameTableKind: None)
- `rt-compiled-load-20261012-05/entry-ir.log.gz`: !58 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-compiled-load-20261012-05/loader-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !808, globals: !2009, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-compiled-load-20261012-05/failure.log.gz`: if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(mode+' controller failed')
- `rt-compiled-load-20261012-05/failure.log.gz`: RuntimeError: native controller failed
- `rt-compiled-load-20261012-05/entry-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-05/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-05/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-05/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-05/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-05/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-05/wor
- `rt-compiled-load-20261012-05/entry-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-05/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-compiled-load-20261012-05/work/entry-optimize.bc", "-o", "/workspaces/repository/results/rt-compiled-load-20261012-05/work/entry-memory-lowering.bc"], "rc": 0}
- `rt-compiled-load-20261012-05/loader-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-05/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-compiled-load-20261012-05/work/loader-assembly-requirements.bc", "-o", "/workspaces/repository/results/rt-compiled-load-20261012-05/work/loader-prepared.bc"], "rc": 0}
- `rt-compiled-load-20261012-05/native/loaded-5-verifier.log.gz`: processed 609 insns (limit 1000000) max_states_per_insn 3 total_states 55 peak_states 55 mark_read 0
- `rt-compiled-load-20261012-05/native/loaded-4-verifier.log.gz`: stack depth 32+0+0
- `rt-compiled-load-20261012-05/native/loaded-4-verifier.log.gz`: processed 609 insns (limit 1000000) max_states_per_insn 3 total_states 55 peak_states 55 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 85 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-compiled-load-20261012-05/native/loaded.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-05/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-05/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-05/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-compiled-load-20261012-05.tar.gz.001.csv](rt-compiled-load-20261012-05.tar.gz.001.csv).
