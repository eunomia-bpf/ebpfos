# proto-acpi-argument-steps-20261014-05.tar.gz

Recorded 2026-10-10 from `results/proto-acpi-argument-steps-20261014-05.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/acpi-argument-verified-steps/analysis.md](../../../experiments/proto/archive/loops/acpi-argument-verified-steps/analysis.md):

> - `results/proto-acpi-argument-steps-20261014-01/`: direct canonical reduction
>   stops with a host heap-corruption diagnostic; no selected output is retained
>   or KVM run claimed. Its cause is not attributed to the verifier.
> - `results/proto-acpi-argument-steps-20261014-extraction/`: LLVM extracts one
>   function and its opcode globals; the first extraction leaves referenced
>   names external. The complete extraction retains all 136 dependent globals,
>   then strips debug. No KVM. Canonical IR stays in place.
> - `results/proto-acpi-argument-steps-20261014-02/`: controls build; all 5,064
>   originals pass. Compiled result export exceeds the host's 240-second serial
>   timeout. That incomplete export supplies no completed comparison claim.
> - `results/proto-acpi-argument-steps-20261014-03/`: transport retry stops on a
>   missing Python import before launching QEMU. No KVM.
> - `results/proto-acpi-argument-steps-20261014-04/`: reuses the exact saved
>   controller/objects/native oracle from 02; the serial timeout becomes 600
>   seconds. All 10,128 control comparisons complete, return zero.
> - `results/proto-acpi-argument-steps-20261014-05/`: both bounded objects emit;
>   the frozen transport lacks its framework import path. No KVM.
> - `results/proto-acpi-argument-steps-20261014-06/`: importing the real transport
>   module fixes setup; C++/C sources are unchanged from 05. The saved original
>   native object and 02 oracle are reused; no duplicate native guest. All
>   10,128 bounded-form comparisons complete, return zero.

Recorded command/input/tool observations:

- `proto-acpi-argument-steps-20261014-05/ir-17.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)
- `proto-acpi-argument-steps-20261014-05/ir-17.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-acpi-argument-steps-20261014-05/ir-65.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-acpi-argument-steps-20261014-05/failure.log.gz`: ModuleNotFoundError: No module named 'kvm_guest'
- `proto-acpi-argument-steps-20261014-05/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-acpi-argument-steps-20261014-05/work/snapshot/experiments/proto/archive/loops/acpi-argument-verified-steps/control.cpp", "/workspaces/repository/results/proto-acpi-argument-steps-20261014-05/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-acpi-argument-steps-20261014-05/work/control"], "rc": 0}
- `proto-acpi-argument-steps-20261014-05/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-acpi-argument-steps-20261014-05/work/snapshot/experiments/proto/archive/loops/acpi-argument-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-acpi-argument-steps-20261014-05/work/reader.bc"], "rc": 0}
- `proto-acpi-argument-steps-20261014-05/ir-17.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-acpi-argument-steps-20261014-05/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/acpi-argument-verified-steps/fused.py", line 27, in main
- `proto-acpi-argument-steps-20261014-05/failure.log.gz`: File "/workspaces/repository/results/proto-acpi-argument-steps-20261014-05/work/snapshot/experiments/proto/archive/loops/acpi-argument-verified-steps/guest.py", line 7, in <module>

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 29 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-acpi-argument-steps-20261014-05.tar.gz.001.csv](proto-acpi-argument-steps-20261014-05.tar.gz.001.csv).
