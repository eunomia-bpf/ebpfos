# rt-direct-link-20261012-04.tar.gz

Recorded 2026-10-10 from `results/rt-direct-link-20261012-04.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt direct link 20261012 04. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-direct-link-20261012-04/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `rt-direct-link-20261012-04/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026
- `rt-direct-link-20261012-04/provider-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-direct-link-20261012-04/compiled/kernel.log.gz`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `rt-direct-link-20261012-04/compiled/control.log.gz`: libbpf: failed to find BTF for extern 'minmax_running_min' [15] section: -2
- `rt-direct-link-20261012-04/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-direct-link-20261012-04/caller-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/loop-counts.so
- `rt-direct-link-20261012-04/caller-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/wide-int
- `rt-direct-link-20261012-04/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-direct-link-20261012-04/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-direct-link-20261012-04/caller-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-04/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-direct-link-20261012-04/work/caller-optimize.bc", "-o", "/workspaces/repository/results/rt-direct-link-20261012-04/work/caller-memory-lowering.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 102 regular files and read 68 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-direct-link-20261012-04/compiled/unlinked-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-direct-link-20261012-04/compiled/state-layout.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-direct-link-20261012-04/compiled/runtime-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-direct-link-20261012-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-direct-link-20261012-04/compiled/roles.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-direct-link-20261012-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-direct-link-20261012-04/compiled/component-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-direct-link-20261012-04/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-direct-link-20261012-04.tar.gz.001.csv](rt-direct-link-20261012-04.tar.gz.001.csv).
