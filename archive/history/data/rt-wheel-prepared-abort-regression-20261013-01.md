# rt-wheel-prepared-abort-regression-20261013-01

Recorded 2026-10-10 from `results/rt-wheel-prepared-abort-regression-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/wheel-prepared-abort-analysis.md](../../archive/experiments/rt-component-runtime/wheel-prepared-abort-analysis.md):

> Primary raw is `results/rt-wheel-prepared-abort-20261013-01`; the fresh preceding
> rejected-load regression is `results/rt-wheel-prepared-abort-regression-20261013-01`.
> Both first builds and all four first guests pass. Each native Linux source and
> compiled eBPF arm runs in a separate four-CPU, 1-GiB KVM guest on L1 Linux
> 7.1.8 #6 SMP PREEMPT, Clang/LLD 18.1.3. Image
> `.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage` has SHA256
> `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
> The compiler and all selected stages are restored from
> `results/rt-vm-registered-direct-20261013-02`; the 7,072-byte selected wheel input
> is reused from `results/rt-wheel-component-20261013-04/source-input.bc.gz`.
> The native original is selected alone from canonical IR using the existing
> extractor. No whole-image preparation/batch or canonical IR/BTF/image copy runs.
> Context.

Recorded command/input/tool observations:

- `rt-wheel-prepared-abort-regression-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !34, splitDebugInlining: false, nameTableKind: None)
- `rt-wheel-prepared-abort-regression-20261013-01/entry2-ir.log.gz`: !60 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-wheel-prepared-abort-regression-20261013-01/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-wheel-prepared-abort-regression-20261013-01/context.json.gz`: load_failure=true
- `rt-wheel-prepared-abort-regression-20261013-01/build-control.log.gz`: {"argv": ["clang++-18", "-O2", "-Wall", "-Wextra", "-Werror", "-static", "-pthread", "-Wl,--gc-sections", "-I", "/workspaces/repository/archive/experiments/rt-component-runtime", "-DRT_OWNER_EFFECTS", "-DRT_OWNER_MIGRATION", "-DRT_WHEEL_LAYOUT", "-DRT_OWNER_ARRIVALS", "-DRT_WHEEL_LOAD_FAILURE", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/archive/experiments/rt-component-runtime/wheel_control.cpp", "/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/load-native.o", "/workspaces/repository/results/rt-wheel-prepared-abort-regression-202610
- `rt-wheel-prepared-abort-regression-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-wheel-prepared-abort-regression-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/identiti
- `rt-wheel-prepared-abort-regression-20261013-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-prepared-abort-regression-20261013-01/work/compiler/identiti
- `rt-wheel-prepared-abort-regression-20261013-01/native/rejected-1-verifier.log.gz`: processed 1 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-wheel-prepared-abort-regression-20261013-01/native/rejected-2-verifier.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-wheel-prepared-abort-regression-20261013-01/native/rejected-3-verifier.log.gz`: processed 1 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 290 regular files and read 199 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-wheel-prepared-abort-regression-20261013-01/compiled/layout-timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-prepared-abort-regression-20261013-01/compiled/held.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-prepared-abort-regression-20261013-01/compiled/load-failures.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-prepared-abort-regression-20261013-01/compiled/ownership.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-prepared-abort-regression-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-prepared-abort-regression-20261013-01/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-prepared-abort-regression-20261013-01/compiled/migrations.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wheel-prepared-abort-regression-20261013-01/compiled/arrival-verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

32 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-wheel-prepared-abort-regression-20261013-01.001.csv](rt-wheel-prepared-abort-regression-20261013-01.001.csv).
