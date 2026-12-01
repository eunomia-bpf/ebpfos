# proto-rtc-format-20261014-06

Recorded 2026-10-10 from `results/proto-rtc-format-20261014-06`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/rtc-format-verified-steps/README.md](../../../experiments/proto/archive/loops/rtc-format-verified-steps/README.md):

> Final result: unsplit reaches 8,193 jumps and rejects after 196,784 processed instructions. The step/group-16 objects independently admit at 4,963/5,054 processed instructions, including their fixture accessors. All 972 native original calls and 1,944 compiled comparisons match, with zero measured errors. Compiled streams contain 138,056 reads, 62,398 memory writes and 127,380 source-edge markers. The 63,690 single-step pending returns equal every observed native source edge, by phase and case; groups produce 3,606 pending returns, maximum 23. Maximum single-step pending is 369. Measurements, cases, analysis. Final raw: `results/proto-rtc-format-20261014-06/`.

Recorded command/input/tool observations:

- `proto-rtc-format-20261014-06/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-rtc-format-20261014-06/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-rtc-format-20261014-06/ir-16.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-rtc-format-20261014-06/selection.json.gz`: per_function.failure_cause=verifier_limit: The sequence of # jumps is too complex.
- `proto-rtc-format-20261014-06/selection.json.gz`: per_function.failure_owner=U
- `proto-rtc-format-20261014-06/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-rtc-format-20261014-06/work/sources/rtc-format-verified-steps/control.cpp", "/workspaces/repository/results/proto-rtc-format-20261014-06/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-rtc-format-20261014-06/work/control"], "rc": 0}
- `proto-rtc-format-20261014-06/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-rtc-format-20261014-06/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-rtc-format-20261014-06/compiled/16-verifier.log.gz`: processed 5054 insns (limit 1000000) max_states_per_insn 1 total_states 302 peak_states 302 mark_read 0
- `proto-rtc-format-20261014-06/native/kernel.log.gz`: [    1.366087] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-rtc-format-20261014-06/native/kernel.log.gz`: [    1.382419] busybox (68) used greatest stack depth: 13848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 81 regular files and read 51 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-rtc-format-20261014-06/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-rtc-format-20261014-06/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-rtc-format-20261014-06/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-rtc-format-20261014-06.001.csv](proto-rtc-format-20261014-06.001.csv).
