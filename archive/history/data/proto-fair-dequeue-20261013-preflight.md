# proto-fair-dequeue-20261013-preflight

Recorded 2026-10-10 from `results/proto-fair-dequeue-20261013-preflight`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto fair dequeue 20261013 preflight. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-fair-dequeue-20261013-preflight/reader-preflight-link.log.gz`: error: linking module flags 'wchar_size': IDs have conflicting values in 'results/proto-fair-dequeue-20261013-preflight/shape-work/reader.bc' and 'llvm-link'
- `proto-fair-dequeue-20261013-preflight/shape-preflight-build-2.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "experiments/proto/archive/loops/fair-dequeue-verified-steps/shape.cpp", "-o", "results/proto-fair-dequeue-20261013-preflight/shape-work/shape"], "rc": 0}
- `proto-fair-dequeue-20261013-preflight/shape-preflight-build-2.log.gz`: In file included from experiments/proto/archive/loops/fair-dequeue-verified-steps/shape.cpp:3:
- `proto-fair-dequeue-20261013-preflight/shape-preflight-build-2.log.gz`: experiments/proto/archive/loops/fair-dequeue-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-fair-dequeue-20261013-preflight/shape-preflight-build.log.gz`: In file included from experiments/proto/archive/loops/fair-dequeue-verified-steps/shape.cpp:3:
- `proto-fair-dequeue-20261013-preflight/shape-preflight-build.log.gz`: experiments/proto/archive/loops/fair-dequeue-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-fair-dequeue-20261013-preflight/reader-preflight-build-2.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "experiments/proto/archive/loops/fair-dequeue-verified-steps/reader.bpf.c", "-o", "results/proto-fair-dequeue-20261013-preflight/shape-work/reader.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-fair-dequeue-20261013-preflight.001.csv](proto-fair-dequeue-20261013-preflight.001.csv).
