# proto-constant-table-peeling-20261014-preflight-02.tar.gz

Recorded 2026-10-10 from `results/proto-constant-table-peeling-20261014-preflight-02.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/constant-table-source-peeling/analysis.md](../../../experiments/proto/archive/loops/constant-table-source-peeling/analysis.md):

> - `results/proto-constant-table-peeling-20261014-preflight/`: the C++ build
>   names an unavailable debug-cleanup utility; no extraction or guest.
> - `results/proto-constant-table-peeling-20261014-preflight-02/`: selected
>   extraction succeeds; the shared C/C++ fixture header needs a `struct` tag;
>   no guest.
> - `results/proto-constant-table-peeling-20261014-preflight-03/` and
>   `-preflight-04/`: the original and cut forms emit, but literal construction
>   refuses a loop that is not in the form required by peeling. Table peeling
>   before comparison inlining is retained; rerunning LoopSimplify/loop-closed
>   SSA after cleanup repairs the subsequent utility precondition. These
>   intermediate changes are not isolated causal pairs. No guest runs.
> - `results/proto-constant-table-peeling-20261014-preflight-05/`: all loops
>   disappear, but the selected-value load through a constant pointer join
>   remains. This stops before specialized emission and KVM.

Recorded command/input/tool observations:

- `proto-constant-table-peeling-20261014-preflight-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-constant-table-peeling-20261014-preflight-02/source-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-constant-table-peeling-20261014-preflight-02/reader-build.log.gz`: /workspaces/repository/results/proto-constant-table-peeling-20261014-preflight-02/work/sources/constant-table-source-peeling/fixture.h:13:37: error: must use 'struct' tag to refer to type 'Table'
- `proto-constant-table-peeling-20261014-preflight-02/failure.log.gz`: RuntimeError: reader-build: In file included from /workspaces/repository/results/proto-constant-table-peeling-20261014-preflight-02/work/sources/constant-table-source-peeling/reader.bpf.c:2:
- `proto-constant-table-peeling-20261014-preflight-02/reader-build.log.gz`: 1 error generated.
- `proto-constant-table-peeling-20261014-preflight-02/shape-build.log.gz`: /workspaces/repository/results/proto-constant-table-peeling-20261014-preflight-02/work/sources/constant-table-source-peeling/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-constant-table-peeling-20261014-preflight-02/failure.log.gz`: /workspaces/repository/results/proto-constant-table-peeling-20261014-preflight-02/work/sources/constant-table-source-peeling/fixture.h:13:37: error: must use 'struct' tag to refer to type 'Table'
- `proto-constant-table-peeling-20261014-preflight-02/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 18 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-constant-table-peeling-20261014-preflight-02.tar.gz.001.csv](proto-constant-table-peeling-20261014-preflight-02.tar.gz.001.csv).
