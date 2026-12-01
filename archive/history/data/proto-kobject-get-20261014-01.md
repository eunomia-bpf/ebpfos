# proto-kobject-get-20261014-01

Recorded 2026-10-10 from `results/proto-kobject-get-20261014-01`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/kobject-get-verified-steps/README.md](../../../experiments/proto/archive/loops/kobject-get-verified-steps/README.md):

> Compressed raw: `results/proto-perf-period-20261014-preflight/`, `results/proto-kobject-get-20261014-preflight/` and `results/proto-kobject-get-20261014-01/`; analysis, attempts, measurements, coverage. The period preflight stops at an absent existing local-exchange binding; no low-level replacement was built. The first KVM pair passes. The report initially failed because default LLVM 18 disassembly printed `<unknown>` for the v3 32-bit atomic; `--mcpu=v3` names the same unchanged bytes correctly. Both dumps and the initial report are retained; no execution rerun was needed. Canonical IR/BTF/images are reused in place; no whole-image batch.

Recorded command/input/tool observations:

- `proto-kobject-get-20261014-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-kobject-get-20261014-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-kobject-get-20261014-01/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-kobject-get-20261014-01/report-notes.json.gz`: observed_report_failure=Initial cmpxchg text assertion failed because LLVM 18 default disassembly printed <unknown> for the v3 32-bit atomic; --mcpu=v3 restores cmpxchg32_32
- `proto-kobject-get-20261014-01/selection.json.gz`: per_function.failure_cause=loop_bound: infinite loop detected at insn #
- `proto-kobject-get-20261014-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-kobject-get-20261014-01/work/sources/kobject-get-verified-steps/control.cpp", "/workspaces/repository/results/proto-kobject-get-20261014-01/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-kobject-get-20261014-01/work/control"], "rc": 0}
- `proto-kobject-get-20261014-01/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-kobject-get-20261014-01/compiled/16-verifier.log.gz`: processed 832 insns (limit 1000000) max_states_per_insn 1 total_states 69 peak_states 69 mark_read 0
- `proto-kobject-get-20261014-01/native/kernel.log.gz`: [    1.240659] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-kobject-get-20261014-01/native/kernel.log.gz`: [    1.250111] busybox (69) used greatest stack depth: 13848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 91 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-kobject-get-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-kobject-get-20261014-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-kobject-get-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-kobject-get-20261014-01.001.csv](proto-kobject-get-20261014-01.001.csv).
