# proto-perf-skip-20261014-02

Recorded 2026-10-10 from `results/proto-perf-skip-20261014-02`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/perf-skip-verified-steps/README.md](../../../experiments/proto/archive/loops/perf-skip-verified-steps/README.md):

> Final result, raw `results/proto-perf-skip-20261014-02/`: unsplit fails E2BIG after 1,000,001 processed instructions, limit 1,000,000. The step verifies at 440 instructions and a group of 16 at 498. Both independently verify `perf_skip_step`; the group has a separate named success. All 960 native cases and 1,920 compiled comparisons match, including 205,560 ordered accesses / 122,136 writes, with zero measured errors. Single-step pending returns exactly match 9,678 independently recovered native back edges; group pending returns total 522. Maximum pending returns are 66/4. Measurements, coverage, analysis.

Recorded command/input/tool observations:

- `proto-perf-skip-20261014-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-perf-skip-20261014-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-perf-skip-20261014-02/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-perf-skip-20261014-02/selection.json.gz`: per_function.failure_cause=verifier_limit: BPF program is too large. Processed # insn
- `proto-perf-skip-20261014-02/selection.json.gz`: per_function.failure_owner=U
- `proto-perf-skip-20261014-02/repeat-audit.json.gz`: compiled_cases_and_verdict_identical=true
- `proto-perf-skip-20261014-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-perf-skip-20261014-02/work/sources/perf-skip-verified-steps/control.cpp", "/workspaces/repository/results/proto-perf-skip-20261014-02/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-perf-skip-20261014-02/work/control"], "rc": 0}
- `proto-perf-skip-20261014-02/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-perf-skip-20261014-02/native/kernel.log.gz`: [    1.892094] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-perf-skip-20261014-02/native/kernel.log.gz`: [    1.908100] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-perf-skip-20261014-02/native/kernel.log.gz`: [    2.113242] control (74) used greatest stack depth: 12632 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 84 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-perf-skip-20261014-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-perf-skip-20261014-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-perf-skip-20261014-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-perf-skip-20261014-02.001.csv](proto-perf-skip-20261014-02.001.csv).
