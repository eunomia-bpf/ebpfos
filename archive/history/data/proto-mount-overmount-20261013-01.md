# proto-mount-overmount-20261013-01

Recorded 2026-10-10 from `results/proto-mount-overmount-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/mount-overmount-verified-steps/analysis.md](../../../experiments/proto/archive/loops/mount-overmount-verified-steps/analysis.md):

> The first controller build under `results/proto-mount-overmount-20261013-01/`
> failed on an extra brace before either guest ran. The successful runner checks
> complete source layouts: mount 312 bytes (sharing flags 264, master 224, group
> 280), embedded vfsmount root at mount byte 32, and mountpoint dentry at byte 16.
> A postprocessing assertion expected field-print lines that the validated shape
> does not emit; correcting that report assertion reuses the completed reports.
> LLVM/Clang 18.1.3 and QEMU 8.2.2 use the existing GCC 13.3.0 Linux #63 dirty
> diagnostic image. It differs from WK's L1 context; verifier/JIT semantics and
> limits remain unchanged. Attempts.

Recorded command/input/tool observations:

- `proto-mount-overmount-20261013-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-mount-overmount-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-mount-overmount-20261013-01/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-mount-overmount-20261013-01/control-build.log.gz`: /workspaces/repository/results/proto-mount-overmount-20261013-01/work/sources/mount-overmount-verified-steps/control.cpp:58:39: error: unused variable 'executed' [-Werror,-Wunused-variable]
- `proto-mount-overmount-20261013-01/control-build.log.gz`: /workspaces/repository/results/proto-mount-overmount-20261013-01/work/sources/mount-overmount-verified-steps/control.cpp:58:50: error: unused variable 'admitted' [-Werror,-Wunused-variable]
- `proto-mount-overmount-20261013-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-mount-overmount-20261013-01/work/sources/mount-overmount-verified-steps/control.cpp", "/workspaces/repository/results/proto-mount-overmount-20261013-01/work/native.o", "/workspaces/repository/results/proto-mount-overmount-20261013-01/work/traced.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-mount-overmount-20261013-01
- `proto-mount-overmount-20261013-01/control-build.log.gz`: 58 |  auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);alignas(64) static Store s;
- `proto-mount-overmount-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-mount-overmount-20261013-01/work/sources/mount-overmount-verified-steps/control.cpp:113:15: note: to match this '('
- `proto-mount-overmount-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-mount-overmount-20261013-01/work/sources/mount-overmount-verified-steps/control.cpp:113:110: error: expected unqualified-id
- `proto-mount-overmount-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-mount-overmount-20261013-01/work/sources/mount-overmount-verified-steps/control.cpp:114:1: error: extraneous closing brace ('}')

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 51 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-mount-overmount-20261013-01.001.csv](proto-mount-overmount-20261013-01.001.csv).
