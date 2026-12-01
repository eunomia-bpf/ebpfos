# proto-xas-load-verified-steps-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-xas-load-verified-steps-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/xas-load-verified-steps/analysis.md](../../../experiments/proto/archive/loops/xas-load-verified-steps/analysis.md):

> `results/proto-xas-load-verified-steps-20261012-01/` stops at host compilation:
> one C++ `auto` declaration incorrectly mixes `IntegerType` and `Type` pointers.
> It emits no object and runs no guest. Giving that declaration the common
> explicit `Type *` repairs construction in the reported attempt. Host logs
> also retain the shared parser driver's renamed unused-function warning and
> mixed x86/BPF target-layout warning before the pass selects BPF. The unused
> driver is never called. Canonical IR/BTF and images are read in place.

Recorded command/input/tool observations:

- `proto-xas-load-verified-steps-20261012-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-xas-load-verified-steps-20261012-01/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-xas-load-verified-steps-20261012-01/source-ir.log.gz`: !3 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-xas-load-verified-steps-20261012-01/source-ir.log.gz`: !335 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !336}
- `proto-xas-load-verified-steps-20261012-01/source-ir.log.gz`: !1136 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1137}
- `proto-xas-load-verified-steps-20261012-01/source-extraction.log.gz`: {"argv": ["llvm-extract-18", "--recursive", "--func=xas_load", "/workspaces/repository/.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc", "-o", "/workspaces/repository/results/proto-xas-load-verified-steps-20261012-01/work/source.bc"], "rc": 0}
- `proto-xas-load-verified-steps-20261012-01/source-ir.log.gz`: {"argv": ["llvm-dis-18", "/workspaces/repository/results/proto-xas-load-verified-steps-20261012-01/work/source.bc", "-o", "-"], "rc": 0}
- `proto-xas-load-verified-steps-20261012-01/failure.log.gz`: /workspaces/repository/results/proto-xas-load-verified-steps-20261012-01/work/sources/xas-load-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-xas-load-verified-steps-20261012-01/failure.log.gz`: /workspaces/repository/results/proto-xas-load-verified-steps-20261012-01/work/sources/xas-load-verified-steps/shape.cpp:15:2: error: 'auto' deduced as 'IntegerType' in declaration of 'u64' and deduced as 'Type' in declaration of 'voidTy'
- `proto-xas-load-verified-steps-20261012-01/failure.log.gz`: 1 warning and 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-xas-load-verified-steps-20261012-01.tar.gz.001.csv](proto-xas-load-verified-steps-20261012-01.tar.gz.001.csv).
