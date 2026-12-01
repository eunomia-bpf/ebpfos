# proto-frequency-resolution-20261013-01

Recorded 2026-10-10 from `results/proto-frequency-resolution-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/frequency-resolution-verified-steps/README.md](../../../experiments/proto/archive/loops/frequency-resolution-verified-steps/README.md):

> Short analysis, attempts, native results.
> Compressed raw: `results/proto-frequency-resolution-20261013-preflight/`
> and `results/proto-frequency-resolution-20261013-01/`; the first pair succeeds.
> Image: existing dirty Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0;
> SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
> Its verifier/JIT and limits are unchanged; it differs from WK's L1 image.
> BPF compilation is LLVM 18.1.3/v3. Private checked accesses do not establish
> live policy-object typing/lifetime, concurrent mutation, real caller admission
> or compiled runtime completion. No CPU frequency is changed.

Recorded command/input/tool observations:

- `proto-frequency-resolution-20261013-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-frequency-resolution-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-frequency-resolution-20261013-01/ir-16.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-frequency-resolution-20261013-01/selection.json.gz`: per_function.failure_cause=verifier_limit: The sequence of # jumps is too complex.
- `proto-frequency-resolution-20261013-01/selection.json.gz`: per_function.failure_owner=U
- `proto-frequency-resolution-20261013-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-frequency-resolution-20261013-01/work/sources/frequency-resolution-verified-steps/control.cpp", "/workspaces/repository/results/proto-frequency-resolution-20261013-01/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-frequency-resolution-20261013-01/work/control"], "rc": 0}
- `proto-frequency-resolution-20261013-01/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-frequency-resolution-20261013-01/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-frequency-resolution-20261013-01/native/kernel.log.gz`: [    5.220711] busybox (70) used greatest stack depth: 13848 bytes left
- `proto-frequency-resolution-20261013-01/native/kernel.log.gz`: [    5.272471] busybox (74) used greatest stack depth: 13808 bytes left
- `proto-frequency-resolution-20261013-01/native/kernel.log.gz`: [    5.443344] control (75) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 80 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-frequency-resolution-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-frequency-resolution-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-frequency-resolution-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-frequency-resolution-20261013-01.001.csv](proto-frequency-resolution-20261013-01.001.csv).
