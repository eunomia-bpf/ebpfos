# rt-compiled-load-20261012-07

Recorded 2026-10-10 from `results/rt-compiled-load-20261012-07`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/load-analysis.md](../../archive/experiments/rt-component-runtime/load-analysis.md):

> Run 07 is the first successful
> native/eBPF pair. Run 08 adds
> the invalid userspace-log regression and checks the final closed descriptor.
> Both component objects and both loader objects are byte-identical between
> these runs. Native execution calls the original Linux source body compiled
> for x86; its native C loader calls the Linux BPF syscall as the loading baseline.
> Only the compiled guest executes the independently loaded BPF source programs.
> Native and compiled guests run separately, four CPUs / 1 GB each.

Recorded command/input/tool observations:

- `rt-compiled-load-20261012-07/entry-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !46, splitDebugInlining: false, nameTableKind: None)
- `rt-compiled-load-20261012-07/entry-ir.log.gz`: !58 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-compiled-load-20261012-07/loader-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !808, globals: !2006, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-compiled-load-20261012-07/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-compiled-load-20261012-07/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-compiled-load-20261012-07/entry-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-07/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-07/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-07/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-07/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-07/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-07/wor
- `rt-compiled-load-20261012-07/entry-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-07/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-compiled-load-20261012-07/work/entry-optimize.bc", "-o", "/workspaces/repository/results/rt-compiled-load-20261012-07/work/entry-memory-lowering.bc"], "rc": 0}
- `rt-compiled-load-20261012-07/loader-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-compiled-load-20261012-07/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-compiled-load-20261012-07/work/loader-assembly-requirements.bc", "-o", "/workspaces/repository/results/rt-compiled-load-20261012-07/work/loader-prepared.bc"], "rc": 0}
- `rt-compiled-load-20261012-07/native/loaded-5-verifier.log.gz`: processed 609 insns (limit 1000000) max_states_per_insn 3 total_states 55 peak_states 55 mark_read 0
- `rt-compiled-load-20261012-07/native/loaded-4-verifier.log.gz`: stack depth 32+0+0
- `rt-compiled-load-20261012-07/native/loaded-4-verifier.log.gz`: processed 609 insns (limit 1000000) max_states_per_insn 3 total_states 55 peak_states 55 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 113 regular files and read 77 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-compiled-load-20261012-07/compiled/loader-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-07/compiled/loaded.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-07/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-07/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-07/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-07/native/loaded.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-07/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-compiled-load-20261012-07/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-compiled-load-20261012-07.001.csv](rt-compiled-load-20261012-07.001.csv).
