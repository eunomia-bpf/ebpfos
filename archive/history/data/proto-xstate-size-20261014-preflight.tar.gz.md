# proto-xstate-size-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-xstate-size-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/xstate-size-verified-steps/README.md](../../../experiments/proto/archive/loops/xstate-size-verified-steps/README.md):

> Compressed raw: `results/proto-xstate-size-20261014-preflight/`, `results/proto-xstate-size-20261014-01/` and `results/proto-xstate-size-20261014-02/`; analysis, attempts, measurements, coverage. The first KVM pair passes all 2,280 originals/4,560 comparisons, but its initial report correctly finds no rounding-overflow case. The failed report remains. Only one fixture size changes for the second pair; compiler transformation and reader sources are identical. Final CSVs refer to the second pair. Canonical IR/BTF/images are reused in place; no whole-image batch.

Recorded command/input/tool observations:

- `proto-xstate-size-20261014-preflight/closure-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-xstate-size-20261014-preflight/source-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-xstate-size-20261014-preflight/machine-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-xstate-size-20261014-preflight/layout-shape-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "experiments/proto/archive/loops/xstate-size-verified-steps/shape.cpp", "-o", "results/proto-xstate-size-20261014-preflight/layout-work/shape"], "rc": 0}
- `proto-xstate-size-20261014-preflight/layout-shape-build.log.gz`: In file included from experiments/proto/archive/loops/xstate-size-verified-steps/shape.cpp:3:
- `proto-xstate-size-20261014-preflight/layout-shape-build.log.gz`: experiments/proto/archive/loops/xstate-size-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-xstate-size-20261014-preflight/closure-shape-build.log.gz`: In file included from experiments/proto/archive/loops/xstate-size-verified-steps/shape.cpp:3:
- `proto-xstate-size-20261014-preflight/closure-shape-build.log.gz`: experiments/proto/archive/loops/xstate-size-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-xstate-size-20261014-preflight/existing-machine-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", ".build/wk-whole-kernel/20261013T221458Z/assembly.so", "-passes=p-x86-lower", "results/proto-xstate-size-20261014-preflight/layout-work/source.bc", "-o", "results/proto-xstate-size-20261014-preflight/layout-work/machine.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-xstate-size-20261014-preflight.tar.gz.001.csv](proto-xstate-size-20261014-preflight.tar.gz.001.csv).
