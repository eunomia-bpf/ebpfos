# proto-deadline-next-20261013-reproduce

Recorded 2026-10-10 from `results/proto-deadline-next-20261013-reproduce`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/deadline-next-verified-steps/analysis.md](../../../experiments/proto/archive/loops/deadline-next-verified-steps/analysis.md):

> The published runner repeats only that selected extraction, or consumes its
> retained compressed leaf. A fresh host extraction/reduction check under
> `results/proto-deadline-next-20261013-reproduce/` reproduces all three forms' instruction bytes in `.text` and `tc`
> exactly; it supplies no new KVM result. Its first full-object equality assertion
> fails because BTF debug paths identify different reader build directories.
> Reproduction keeps that difference, including BTF and line
> metadata, instead of treating object identity as a requirement. The source-layout reduction removes
> unused module text and declarations, without touching any source instruction.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-deadline-next-20261013-reproduce/reader.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/experiments/proto/archive/loops/deadline-next-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-deadline-next-20261013-reproduce/work/reader.bc"], "rc": 0}
- `proto-deadline-next-20261013-reproduce/shape-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "/workspaces/repository/experiments/proto/archive/loops/deadline-next-verified-steps/shape.cpp", "-o", "/workspaces/repository/results/proto-deadline-next-20261013-reproduce/work/shape"], "rc": 0}
- `proto-deadline-next-20261013-reproduce/shape-build.log.gz`: In file included from /workspaces/repository/experiments/proto/archive/loops/deadline-next-verified-steps/shape.cpp:3:
- `proto-deadline-next-20261013-reproduce/shape-build.log.gz`: /workspaces/repository/experiments/proto/archive/loops/deadline-next-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-deadline-next-20261013-reproduce.001.csv](proto-deadline-next-20261013-reproduce.001.csv).
