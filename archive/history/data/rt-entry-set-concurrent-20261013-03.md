# rt-entry-set-concurrent-20261013-03

Recorded 2026-10-10 from `results/rt-entry-set-concurrent-20261013-03`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt entry set concurrent 20261013 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-entry-set-concurrent-20261013-03/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)
- `rt-entry-set-concurrent-20261013-03/entry2-ir.log.gz`: !125 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-entry-set-concurrent-20261013-03/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-entry-set-concurrent-20261013-03/failure.log.gz`: if gzip.decompress((out/mode/(name+'.rc.gz')).read_bytes()).strip()!=expected:raise RuntimeError(mode+' '+name+' failed')
- `rt-entry-set-concurrent-20261013-03/failure.log.gz`: RuntimeError: native control failed
- `rt-entry-set-concurrent-20261013-03/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-entry-set-concurrent-20261013-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/resul
- `rt-entry-set-concurrent-20261013-03/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-concurrent-20261013-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/resul
- `rt-entry-set-concurrent-20261013-03/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-entry-set-concurrent-20261013-03/native/entry-99-0-loaded-0.log.gz`: R2 unbounded memory access, make sure to bounds check any such access
- `rt-entry-set-concurrent-20261013-03/native/entry-99-0-loaded-0.log.gz`: processed 38 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 287 regular files and read 104 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-entry-set-concurrent-20261013-03.001.csv](rt-entry-set-concurrent-20261013-03.001.csv).
