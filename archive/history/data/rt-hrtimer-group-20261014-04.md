# rt-hrtimer-group-20261014-04

Recorded 2026-10-10 from `results/rt-hrtimer-group-20261014-04`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/hrtimer-group-analysis.md](../../archive/experiments/rt-component-runtime/hrtimer-group-analysis.md):

> Attempt `results/rt-hrtimer-group-20261014-04/` clears the loop stop, then
> rejects pointer bitwise AND at 214,827 processed instructions. The initializer's
> actual pointer-or-NULL select became an integer mask in BPF selection. The
> late C++ packager now preserves pointer alternatives with branches and a PHI,
> without moving either arm, speculating loads or converting addresses to integers.
> The host regression checks retained reader/scalar contracts, exclusions for
> memory/pointer computations, the pointer PHI and actual BPF instruction selection.
> Re-emitting the preceding fair component preserves both executable sections.

Recorded command/input/tool observations:

- `rt-hrtimer-group-20261014-04/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !295, splitDebugInlining: false, nameTableKind: None)
- `rt-hrtimer-group-20261014-04/entry2-ir.log.gz`: !322 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-hrtimer-group-20261014-04/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !295, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-hrtimer-group-20261014-04/context-test-early-launch.log.gz`: FileNotFoundError: [Errno 2] No such file or directory: PosixPath('/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/context')
- `rt-hrtimer-group-20261014-04/failure.log.gz`: AssertionError: ('native', 'control.rc')
- `rt-hrtimer-group-20261014-04/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-hrtimer-group-20261014-04/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/wor
- `rt-hrtimer-group-20261014-04/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-04/wor
- `rt-hrtimer-group-20261014-04/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-hrtimer-group-20261014-04/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-hrtimer-group-20261014-04/native/component-0-verifier.log.gz`: processed 214827 insns (limit 1000000) max_states_per_insn 44 total_states 3757 peak_states 486 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 218 regular files and read 144 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-hrtimer-group-20261014-04/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-hrtimer-group-20261014-04.001.csv](rt-hrtimer-group-20261014-04.001.csv).
