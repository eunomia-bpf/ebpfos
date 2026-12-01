# proto-delay-tsc-20261014-02

Recorded 2026-10-10 from `results/proto-delay-tsc-20261014-02`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/delay-tsc-verified-steps/README.md](../../../experiments/proto/archive/loops/delay-tsc-verified-steps/README.md):

> Compressed raw: `results/proto-delay-tsc-20261014-preflight/`, `results/proto-delay-tsc-20261014-01/` and `results/proto-delay-tsc-20261014-02/`; analysis, attempts.csv, context.csv. The first controller link failed on five observation-label definitions instead of extern declarations, before any KVM run. Its executable sections match the repaired attempt; BPF debug build paths differ. The second attempt's guests pass. Two report-only assertions were corrected: anonymous SSA numbering changed after debug removal, and full-object comparison included those debug paths. No compiler or guest rerun followed. Canonical IR/BTF/images stay in place; no whole-image batch runs.

Recorded command/input/tool observations:

- `proto-delay-tsc-20261014-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-delay-tsc-20261014-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-delay-tsc-20261014-02/ir-16.log.gz`: !33 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-delay-tsc-20261014-02/report-first-failure.log.gz`: First report failed in source-number assertion: strip-debug and named blocks renumber anonymous SSA values. No compiler or guest change.
- `proto-delay-tsc-20261014-02/report-second-failure.log.gz`: First report retry failed on overly broad full-object equality across frozen build paths. BPF debug paths differ. Correct comparison is executable sections; no compiler or guest change.
- `proto-delay-tsc-20261014-02/pause-16.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", "/workspaces/repository/.build/wk-whole-kernel/20261013T221458Z/assembly.so", "-passes=p-x86-lower", "/workspaces/repository/results/proto-delay-tsc-20261014-02/work/16-full.bc", "-o", "/workspaces/repository/results/proto-delay-tsc-20261014-02/work/16-lowered.bc"], "rc": 0}
- `proto-delay-tsc-20261014-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-delay-tsc-20261014-02/work/sources/delay-tsc-verified-steps/control.cpp", "/workspaces/repository/results/proto-delay-tsc-20261014-02/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-delay-tsc-20261014-02/work/control"], "rc": 0}
- `proto-delay-tsc-20261014-02/native/kernel.log.gz`: [    1.282656] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-delay-tsc-20261014-02/native/kernel.log.gz`: [    1.299388] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-delay-tsc-20261014-02/native/kernel.log.gz`: [    2.357997] control (74) used greatest stack depth: 13808 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 89 regular files and read 58 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-delay-tsc-20261014-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-delay-tsc-20261014-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-delay-tsc-20261014-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-delay-tsc-20261014-02/compiled/pending.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-delay-tsc-20261014-02.001.csv](proto-delay-tsc-20261014-02.001.csv).
