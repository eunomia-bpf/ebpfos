# proto-cpufreq-unsorted-20261013-01

Recorded 2026-10-10 from `results/proto-cpufreq-unsorted-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/cpufreq-unsorted-verified-steps/README.md](../../../experiments/proto/archive/loops/cpufreq-unsorted-verified-steps/README.md):

> Short analysis, attempts, native results.
> Compressed raw: `results/proto-cpufreq-unsorted-20261013-preflight/`,
> `results/proto-cpufreq-unsorted-20261013-01/` and
> `results/proto-cpufreq-unsorted-20261013-02/`; `-02/` is complete.
> Image SHA256:
> `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
> This existing dirty GCC-built diagnostic image differs from WK's L1 image;
> the measurements are scoped prototype results.

Recorded command/input/tool observations:

- `proto-cpufreq-unsorted-20261013-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-cpufreq-unsorted-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-cpufreq-unsorted-20261013-01/ir-16.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-cpufreq-unsorted-20261013-01/control-build.log.gz`: /usr/bin/ld: final link failed: bad value
- `proto-cpufreq-unsorted-20261013-01/control-build.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `proto-cpufreq-unsorted-20261013-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-cpufreq-unsorted-20261013-01/work/sources/cpufreq-unsorted-verified-steps/control.cpp", "/workspaces/repository/results/proto-cpufreq-unsorted-20261013-01/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-cpufreq-unsorted-20261013-01/work/control"], "rc": 1}
- `proto-cpufreq-unsorted-20261013-01/failure.log.gz`: RuntimeError: control-build: /usr/bin/ld: /workspaces/repository/results/proto-cpufreq-unsorted-20261013-01/work/control: hidden symbol `__tracepoint_amd_pstate_cppc_req2' isn't defined
- `proto-cpufreq-unsorted-20261013-01/failure.log.gz`: /usr/bin/ld: final link failed: bad value
- `proto-cpufreq-unsorted-20261013-01/failure.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 45 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-cpufreq-unsorted-20261013-01.001.csv](proto-cpufreq-unsorted-20261013-01.001.csv).
