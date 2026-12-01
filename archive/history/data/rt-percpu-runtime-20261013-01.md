# rt-percpu-runtime-20261013-01

Recorded 2026-10-10 from `results/rt-percpu-runtime-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt percpu runtime 20261013 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-percpu-runtime-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !85, splitDebugInlining: false, nameTableKind: None)
- `rt-percpu-runtime-20261013-01/entry2-ir.log.gz`: !125 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-percpu-runtime-20261013-01/runtime-owner-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !842, globals: !2095, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-percpu-runtime-20261013-01/failure.log.gz`: if gzip.decompress((out/mode/(name+'.rc.gz')).read_bytes()).strip()!=expected:raise RuntimeError(mode+' '+name+' failed')
- `rt-percpu-runtime-20261013-01/failure.log.gz`: RuntimeError: native control failed
- `rt-percpu-runtime-20261013-01/manager2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/manager2-idioms.bc", "-o", "/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/manager2-assembly.bc"], "rc": 0}
- `rt-percpu-runtime-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-percpu-runtime-20261013-01/runtime-owner-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-percpu-runtime-20261013-01/work/compi
- `rt-percpu-runtime-20261013-01/native/runtime-0-1.log.gz`: processed 11449 insns (limit 1000000) max_states_per_insn 5 total_states 688 peak_states 659 mark_read 0
- `rt-percpu-runtime-20261013-01/native/entry-99-0-loaded-0.log.gz`: processed 1055 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0
- `rt-percpu-runtime-20261013-01/native/entry-0-0-loaded-3.log.gz`: processed 1057 insns (limit 1000000) max_states_per_insn 5 total_states 76 peak_states 61 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 374 regular files and read 150 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-percpu-runtime-20261013-01/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-percpu-runtime-20261013-01/native/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-percpu-runtime-20261013-01/native/sets.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-percpu-runtime-20261013-01/native/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-percpu-runtime-20261013-01/native/concurrent.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-percpu-runtime-20261013-01/native/handover.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-percpu-runtime-20261013-01/native/runtime.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-percpu-runtime-20261013-01/native/arrivals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-percpu-runtime-20261013-01.001.csv](rt-percpu-runtime-20261013-01.001.csv).
