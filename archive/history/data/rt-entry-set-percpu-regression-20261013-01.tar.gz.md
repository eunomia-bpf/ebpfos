# rt-entry-set-percpu-regression-20261013-01.tar.gz

Recorded 2026-10-10 from `results/rt-entry-set-percpu-regression-20261013-01.tar.gz`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/entry-set-percpu-analysis.md](../../archive/experiments/rt-component-runtime/entry-set-percpu-analysis.md):

> The previous `--runtime-handover` mode passes separate native/eBPF KVM under
> `results/rt-entry-set-percpu-regression-20261013-01/`: nine runtime loads/closes,
> eight replacements, four held calls, four saved continuations and 152 completed
> inputs/304 source calls. All 13 complete streams equal the prior pushed
> `results/rt-entry-set-runtime-20261013-03/`. Expanded failed work is compressed
> only after this analysis and CSV are pushed; raw logs and snapshots remain.

Recorded command/input/tool observations:

- `rt-entry-set-percpu-regression-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)
- `rt-entry-set-percpu-regression-20261013-01/entry2-ir.log.gz`: !83 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-entry-set-percpu-regression-20261013-01/runtime-owner-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !842, globals: !2095, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-entry-set-percpu-regression-20261013-01/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-entry-set-percpu-regression-20261013-01/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-entry-set-percpu-regression-20261013-01/manager2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/manager2-idioms.bc", "-o", "/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/manager2-assembly.bc"], "rc": 0}
- `rt-entry-set-percpu-regression-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-entry-set-percpu-regression-20261013-01/runtime-owner-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/offsets.so", "-load-pass-plugin=/works
- `rt-entry-set-percpu-regression-20261013-01/native/entry-2-1-rejected.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-entry-set-percpu-regression-20261013-01/manager2-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/compiler/identities.so", "-load-pass-
- `rt-entry-set-percpu-regression-20261013-01/manager1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/manager-assembly-requirements.bc", "-o", "/workspaces/repository/results/rt-entry-set-percpu-regression-20261013-01/work/manager1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 335 regular files and read 251 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-entry-set-percpu-regression-20261013-01/compiled/runtime-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-percpu-regression-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-percpu-regression-20261013-01/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-percpu-regression-20261013-01/compiled/sets.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-percpu-regression-20261013-01/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-percpu-regression-20261013-01/compiled/arrival-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-percpu-regression-20261013-01/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-entry-set-percpu-regression-20261013-01/compiled/runtime-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

36 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-entry-set-percpu-regression-20261013-01.tar.gz.001.csv](rt-entry-set-percpu-regression-20261013-01.tar.gz.001.csv), [rt-entry-set-percpu-regression-20261013-01.tar.gz.002.csv](rt-entry-set-percpu-regression-20261013-01.tar.gz.002.csv).
