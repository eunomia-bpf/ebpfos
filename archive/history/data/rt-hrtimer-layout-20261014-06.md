# rt-hrtimer-layout-20261014-06

Recorded 2026-10-10 from `results/rt-hrtimer-layout-20261014-06`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/hrtimer-layout-analysis.md](../../archive/experiments/rt-component-runtime/hrtimer-layout-analysis.md):

> Compressed raw: `results/rt-hrtimer-layout-20261014-06/`. Four-vCPU, 1-GiB
> owned KVM guests run native Linux code and compiled eBPF separately, with 128
> acknowledged BusyBox mount/file requests. Native never falls back from a BPF
> source entry: its source functions are independently selected original IR.
> The compiled guest executes the verified entries and compiled runtime.

Recorded command/input/tool observations:

- `rt-hrtimer-layout-20261014-06/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !303, splitDebugInlining: false, nameTableKind: None)
- `rt-hrtimer-layout-20261014-06/entry2-ir.log.gz`: !330 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-hrtimer-layout-20261014-06/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !303, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-hrtimer-layout-20261014-06/extraction-initial.log.gz`: AssertionError: [(688, 255, 65), (689, 255, 0), (690, 255, 0), (691, 255, 0), (692, 255, 0), (693, 255, 0), (694, 255, 0), (695, 255, 0)]
- `rt-hrtimer-layout-20261014-06/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-hrtimer-layout-20261014-06/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-hrtimer-layout-20261014-06/basic-entry2-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-hrtimer-layout-20261014-06/work/basic/entry2.bc", "-o", "/workspaces/repository/results/rt-hrtimer-layout-20261014-06/work/basic/entry2-idioms.bc"], "rc": 0}
- `rt-hrtimer-layout-20261014-06/rebuilt-manager-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-04/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-hrtimer-layout-20261014-06/work/manager-optimize.bc", "-o", "/workspaces/repository/results/rt-hrtimer-layout-20261014-06/work/manager-memory-lowering.bc"], "rc": 0}
- `rt-hrtimer-layout-20261014-06/native/component-8-verifier.log.gz`: processed 649175 insns (limit 1000000) max_states_per_insn 57 total_states 11580 peak_states 1178 mark_read 0
- `rt-hrtimer-layout-20261014-06/native/component-5-verifier.log.gz`: processed 648726 insns (limit 1000000) max_states_per_insn 58 total_states 11571 peak_states 1154 mark_read 0
- `rt-hrtimer-layout-20261014-06/native/component-1-verifier.log.gz`: processed 648726 insns (limit 1000000) max_states_per_insn 58 total_states 11571 peak_states 1154 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 338 regular files and read 239 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-hrtimer-layout-20261014-06/compiled/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-06/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-06/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-06/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-06/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-06/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-06/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-hrtimer-layout-20261014-06/compiled/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-hrtimer-layout-20261014-06.001.csv](rt-hrtimer-layout-20261014-06.001.csv).
